from django.db import models


class NurseGroup(models.Model):
    """护士分组"""
    name = models.CharField(max_length=50, verbose_name="组名")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "护士分组"
        verbose_name_plural = "护士分组"

    def __str__(self):
        return self.name


class Nurse(models.Model):
    """护士模型"""
    ROLE_CHOICES = [
        ('leader', '组长'),
        ('member', '组员'),
    ]

    SHIFT_CHOICES = [
        ('day', '白班'),
        ('night', '夜班'),
        ('off', '休息'),
    ]

    name = models.CharField(max_length=50, verbose_name="姓名")
    employee_id = models.CharField(max_length=20, unique=True, verbose_name="工号")
    phone = models.CharField(max_length=20, blank=True, verbose_name="电话")
    email = models.EmailField(blank=True, verbose_name="邮箱")
    group = models.ForeignKey(NurseGroup, on_delete=models.SET_NULL, null=True, blank=True, related_name='nurses', verbose_name="所属分组")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member', verbose_name="角色")
    is_active = models.BooleanField(default=True, verbose_name="是否在职")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "护士"
        verbose_name_plural = "护士"
        ordering = ['employee_id']

    def __str__(self):
        return f"{self.name} ({self.get_role_display()})"
