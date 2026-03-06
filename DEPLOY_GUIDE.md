=========================================
  手术室排班系统 - 服务器部署指南
=========================================

一、上传项目到服务器
------------------
方法1: 通过宝塔面板上传
- 登录宝塔面板
- 文件管理 -> 上传本地的 operation_room_schedule 文件夹
- 上传到 /www/wwwroot/ 目录

方法2: 通过宝塔终端
cd /www/wwwroot
git clone 你的仓库地址
（如果没有仓库，需要把本地文件压缩后上传）


二、安装依赖（SSH终端执行）
------------------
# 1. 进入项目目录
cd /www/wwwroot/operation_room_schedule

# 2. 创建虚拟环境
python3 -m venv venv

# 3. 激活虚拟环境
source venv/bin/activate

# 4. 安装依赖
pip install django gunicorn pillow

# 5. 收集静态文件
python manage.py collectstatic --noinput


三、配置Django settings.py
------------------
编辑 settings.py，修改以下内容：

ALLOWED_HOSTS = ['你的服务器IP', 'localhost', '127.0.0.1']

# 如果用MySQL数据库（推荐），修改：
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'operation_room_schedule',
        'USER': 'root',
        'PASSWORD': '你的数据库密码',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}

# 如果用SQLite（简单），保持默认


四、配置Gunicorn（SSH终端执行）
------------------
# 1. 创建Gunicorn配置文件
cat > /www/wwwroot/operation_room_schedule/gunicorn_config.py << 'EOF'
bind = "127.0.0.1:8000"
workers = 3
worker_class = "sync"
max_requests = 1000
timeout = 30
EOF

# 2. 测试Gunicorn
gunicorn operation_room_schedule.wsgi:application -c /www/wwwroot/operation_room_schedule/gunicorn_config.py


五、配置宝塔网站
------------------
1. 登录宝塔面板
2. 网站 -> 添加站点
3. 填写域名或IP
4. 创建数据库（MySQL）
5. 导入本地数据库：
   - 本地导出：mysqldump -u root -p operation_room_schedule > db.sql
   - 服务器导入：mysql -u root -p operation_room_schedule < db.sql
6. 网站设置 -> 反向代理 -> 添加反向代理
   - 代理名称：operation_room_schedule
   - 目标URL：http://127.0.0.1:8000
   - 发送域名：$host


六、常用命令
------------------
# 重启Gunicorn
pkill gunicorn
cd /www/wwwroot/operation_room_schedule
source venv/bin/activate
gunicorn operation_room_schedule.wsgi:application -c gunicorn_config.py &

# 查看日志
tail -f /var/log/nginx/error.log


=========================================
如果有问题，联系老王！
=========================================
