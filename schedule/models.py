from django.db import models
from django.utils import timezone


class WeeklySchedule(models.Model):
    """周排班模型"""
    WEEKDAY_CHOICES = [
        (1, '周一'),
        (2, '周二'),
        (3, '周三'),
        (4, '周四'),
        (5, '周五'),
        (6, '周六'),
        (7, '周日'),
    ]

    SHIFT_CHOICES = [
        ('day', '白班'),
        ('night', '夜班'),
        ('off', '休息'),
    ]

    week_start_date = models.DateField(verbose_name="周开始日期")
    weekday = models.IntegerField(choices=WEEKDAY_CHOICES, verbose_name="星期")
    nurse = models.ForeignKey('nurse.Nurse', on_delete=models.CASCADE, related_name='weekly_schedules', verbose_name="护士")
    shift = models.CharField(max_length=10, choices=SHIFT_CHOICES, verbose_name="班次")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        verbose_name = "周排班"
        verbose_name_plural = "周排班"
        unique_together = [['week_start_date', 'weekday', 'nurse']]
        ordering = ['week_start_date', 'weekday']

    def __str__(self):
        return f"{self.nurse.name} - {self.get_weekday_display()} - {self.get_shift_display()}"


class DailySchedule(models.Model):
    """日排班模型"""
    schedule_date = models.DateField(verbose_name="排班日期")
    week_start_date = models.DateField(verbose_name="对应周开始日期", help_text="用于关联周排班")
    is_published = models.BooleanField(default=False, verbose_name="是否已发布")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        verbose_name = "日排班"
        verbose_name_plural = "日排班"
        unique_together = [['schedule_date']]
        ordering = ['-schedule_date']

    def __str__(self):
        return f"{self.schedule_date} 日排班"


class DailyScheduleDetail(models.Model):
    """日排班详情 - 每个手术间的护士分配"""
    ROLE_IN_ROOM_CHOICES = [
        ('scrub', '洗手护士'),
        ('circulating', '巡回护士'),
    ]

    daily_schedule = models.ForeignKey(DailySchedule, on_delete=models.CASCADE, related_name='details', verbose_name="日排班")
    room = models.ForeignKey('operating_room.OperatingRoom', on_delete=models.CASCADE, related_name='daily_schedules', verbose_name="手术间")
    # 洗手护士（2人）
    scrub_nurse = models.ForeignKey('nurse.Nurse', on_delete=models.SET_NULL, null=True, blank=True, related_name='scrub_assignments', verbose_name="洗手护士1")
    scrub_nurse2 = models.ForeignKey('nurse.Nurse', on_delete=models.SET_NULL, null=True, blank=True, related_name='scrub_assignments2', verbose_name="洗手护士2")
    # 巡回护士（2人）
    circulating_nurse = models.ForeignKey('nurse.Nurse', on_delete=models.SET_NULL, null=True, blank=True, related_name='circulating_assignments', verbose_name="巡回护士1")
    circulating_nurse2 = models.ForeignKey('nurse.Nurse', on_delete=models.SET_NULL, null=True, blank=True, related_name='circulating_assignments2', verbose_name="巡回护士2")
    notes = models.TextField(blank=True, verbose_name="备注")
    # 锁定功能字段
    is_locked = models.BooleanField(default=False, verbose_name="是否锁定")
    locked_at = models.DateTimeField(null=True, blank=True, verbose_name="锁定时间")
    # 已锁定护士（该护士不能被分配到其他房间）
    locked_nurses = models.ManyToManyField('nurse.Nurse', related_name='locked_in_rooms', blank=True, verbose_name="已锁定护士")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        verbose_name = "日排班详情"
        verbose_name_plural = "日排班详情"
        unique_together = [['daily_schedule', 'room']]
        ordering = ['room__room_number']

    def __str__(self):
        return f"{self.daily_schedule.schedule_date} - {self.room.room_number}"


class ShiftType(models.Model):
    """班种类别"""
    name = models.CharField(max_length=50, verbose_name="班种名称")
    code = models.CharField(max_length=20, unique=True, verbose_name="班种代码")
    color = models.CharField(max_length=20, default='#3498db', verbose_name="颜色")
    start_time = models.TimeField(verbose_name="开始时间")
    end_time = models.TimeField(verbose_name="结束时间")
    is_night = models.BooleanField(default=False, verbose_name="是否夜班")
    description = models.CharField(max_length=200, blank=True, verbose_name="描述")
    is_active = models.BooleanField(default=True, verbose_name="是否启用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "班种"
        verbose_name_plural = "班种"
        ordering = ['start_time']

    def __str__(self):
        return self.name


class SchedulingRule(models.Model):
    """排班规则"""
    name = models.CharField(max_length=100, verbose_name="规则名称")
    group = models.ForeignKey('nurse.NurseGroup', on_delete=models.CASCADE, verbose_name="适用分组")
    shift_type = models.ForeignKey(ShiftType, on_delete=models.CASCADE, verbose_name="班种")
    pattern = models.JSONField(verbose_name="排班模式", help_text="如: [1,0,1,0] 表示上1休1，1=上班，0=休息")
    is_active = models.BooleanField(default=True, verbose_name="是否启用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        verbose_name = "排班规则"
        verbose_name_plural = "排班规则"
        unique_together = [['name', 'group']]

    def __str__(self):
        return f"{self.name} - {self.group.name}"
