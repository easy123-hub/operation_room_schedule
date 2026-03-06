from django.urls import path
from . import views

urlpatterns = [
    path('home/', views.home, name='home'),
    path('', views.schedule_index, name='schedule_index'),
    path('weekly/', views.weekly_schedule_list, name='weekly_schedule'),
    path('weekly/save/', views.weekly_schedule_save, name='weekly_schedule_save'),
    path('weekly/push/', views.push_week_to_daily, name='push_week_to_daily'),
    path('daily/push-date/', views.push_date_from_week, name='push_date_from_week'),
    path('weekly/batch/', views.batch_weekly_schedule, name='batch_weekly_schedule'),
    path('weekly/batch-by-group/', views.batch_weekly_schedule_by_group, name='batch_weekly_schedule_by_group'),
    path('weekly/auto-generate/', views.auto_generate_weekly_schedule, name='auto_generate_weekly_schedule'),
    path('weekly/export/', views.export_weekly_schedule, name='export_weekly_schedule'),
    path('daily/', views.daily_schedule_list, name='daily_schedule'),
    path('daily/weekly/', views.daily_schedule_weekly, name='daily_schedule_weekly'),
    path('daily/push/', views.push_to_daily, name='push_to_daily'),
    path('daily/update/', views.update_daily_schedule_detail, name='update_daily_detail'),
    path('daily/lock/', views.lock_daily_schedule_detail, name='lock_daily_detail'),
    path('daily/publish/', views.publish_daily_schedule, name='publish_daily_schedule'),
    path('daily/export/', views.export_daily_schedule, name='export_daily_schedule'),
    path('api/nurses-by-shift/', views.get_nurses_by_shift, name='nurses_by_shift'),
    path('api/locked-nurses/', views.get_locked_nurses, name='locked_nurses'),
    path('api/shift-types/', views.get_shift_types, name='shift_types'),
    path('api/shift-type/create/', views.shift_type_create, name='shift_type_create'),
    path('api/shift-type/delete/', views.shift_type_delete, name='shift_type_delete'),
]
