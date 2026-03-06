from django.contrib import admin
from .models import WeeklySchedule, DailySchedule, DailyScheduleDetail


@admin.register(WeeklySchedule)
class WeeklyScheduleAdmin(admin.ModelAdmin):
    list_display = ['week_start_date', 'weekday', 'nurse', 'shift']
    list_filter = ['week_start_date', 'weekday', 'shift']
    search_fields = ['nurse__name', 'nurse__employee_id']
    date_hierarchy = 'week_start_date'


@admin.register(DailySchedule)
class DailyScheduleAdmin(admin.ModelAdmin):
    list_display = ['schedule_date', 'week_start_date', 'is_published']
    list_filter = ['is_published']
    date_hierarchy = 'schedule_date'


@admin.register(DailyScheduleDetail)
class DailyScheduleDetailAdmin(admin.ModelAdmin):
    list_display = ['daily_schedule', 'room', 'scrub_nurse', 'circulating_nurse']
    list_filter = ['daily_schedule__schedule_date']
    search_fields = ['room__room_number', 'scrub_nurse__name', 'circulating_nurse__name']
