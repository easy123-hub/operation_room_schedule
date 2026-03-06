from django.contrib import admin
from .models import NurseGroup, Nurse


@admin.register(NurseGroup)
class NurseGroupAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']


@admin.register(Nurse)
class NurseAdmin(admin.ModelAdmin):
    list_display = ['name', 'employee_id', 'phone', 'group', 'role', 'is_active']
    list_filter = ['role', 'group', 'is_active']
    search_fields = ['name', 'employee_id', 'phone']
    list_editable = ['is_active']
