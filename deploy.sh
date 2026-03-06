#!/bin/bash

# 手术室排班系统 - 一键部署脚本
# 运行方式: bash deploy.sh

set -e

echo "========================================="
echo "  手术室排班系统 - 一键部署"
echo "========================================="

# 1. 更新系统
echo "[1/8] 更新系统..."
apt update && apt upgrade -y

# 2. 安装Python和依赖
echo "[2/8] 安装Python和依赖..."
apt install -y python3 python3-pip python3-venv python3-dev libpq-dev nginx

# 3. 创建项目目录
echo "[3/8] 创建项目目录..."
mkdir -p /var/www/operation_room_schedule
cd /var/www/operation_room_schedule

# 4. 上传项目文件（你需要先手动上传项目到这里）
# 或者用git clone如果你有仓库

# 5. 创建虚拟环境
echo "[4/8] 创建虚拟环境..."
python3 -m venv venv
source venv/bin/activate

# 6. 安装Python包
echo "[5/8] 安装Python包..."
pip install --upgrade pip
pip install django gunicorn psycopg2-binary pillow

# 7. 配置Django
echo "[6/8] 配置Django..."
# 复制.env.example为.env并修改配置
if [ ! -f .env ]; then
    cp .env.example .env 2>/dev/null || true
fi

# 8. 收集静态文件
echo "[7/8] 收集静态文件..."
python3 manage.py collectstatic --noinput

# 9. 配置Gunicorn
echo "[8/8] 配置Gunicorn和Nginx..."

# 创建Gunicorn启动脚本
cat > /etc/systemd/system/gunicorn.service << 'EOF'
[Unit]
Description=gunicorn daemon for operation_room_schedule
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/var/www/operation_room_schedule
ExecStart=/var/www/operation_room_schedule/venv/bin/gunicorn --workers 3 --bind unix:/var/www/operation_room_schedule/gunicorn.sock operation_room_schedule.wsgi:application
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=on-failure

[Install]
WantedBy=multi-user.target
EOF

# 配置Nginx
cat > /etc/nginx/sites-available/operation_room_schedule << 'EOF'
upstream app {
    server unix:/var/www/operation_room_schedule/gunicorn.sock;
}

server {
    listen 80;
    server_name your_server_ip;  # 替换为你的服务器IP或域名

    location / {
        proxy_pass http://app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /var/www/operation_room_schedule/static/;
    }

    location /media/ {
        alias /var/www/operation_room_schedule/media/;
    }
}
EOF

# 启用Nginx配置
ln -sf /etc/nginx/sites-available/operation_room_schedule /etc/nginx/sites-enabled/
nginx -t

# 启动服务
systemctl daemon-reload
systemctl enable gunicorn
systemctl start gunicorn
systemctl restart nginx

echo ""
echo "========================================="
echo "  部署完成！"
echo "========================================="
echo "请访问: http://你的服务器IP"
echo ""
echo "如果需要修改配置:"
echo "1. 编辑 /var/www/operation_room_schedule/operation_room_schedule/settings.py"
echo "2. 修改 ALLOWED_HOSTS 为你的服务器IP"
echo "3. 重启: systemctl restart gunicorn"
