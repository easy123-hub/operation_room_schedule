from django.db import models


class OperatingRoom(models.Model):
    """手术间模型"""
    ROOM_TYPE_CHOICES = [
        ('general', '普通手术间'),
        ('special', '特殊手术间'),
        ('emergency', '急诊手术间'),
    ]

    room_number = models.CharField(max_length=10, unique=True, verbose_name="手术间编号")
    name = models.CharField(max_length=100, verbose_name="手术间名称")
    room_type = models.CharField(max_length=20, choices=ROOM_TYPE_CHOICES, default='general', verbose_name="手术间类型")
    is_active = models.BooleanField(default=True, verbose_name="是否启用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "手术间"
        verbose_name_plural = "手术间"
        ordering = ['room_number']

    def __str__(self):
        return f"{self.room_number} - {self.name}"


class RoomLeaderBinding(models.Model):
    """手术间与组长绑定关系"""
    room = models.ForeignKey(OperatingRoom, on_delete=models.CASCADE, related_name='leader_bindings', verbose_name="手术间")
    leader = models.ForeignKey('nurse.Nurse', on_delete=models.CASCADE, related_name='room_bindings', verbose_name="组长")
    is_active = models.BooleanField(default=True, verbose_name="是否生效")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "手术间组长绑定"
        verbose_name_plural = "手术间组长绑定"
        unique_together = [['room', 'leader']]

    def __str__(self):
        return f"{self.room.room_number} - {self.leader.name}"
