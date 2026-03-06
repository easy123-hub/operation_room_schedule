from django.contrib import admin
from .models import OperatingRoom, RoomLeaderBinding


@admin.register(OperatingRoom)
class OperatingRoomAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'name', 'room_type', 'is_active']
    list_filter = ['room_type', 'is_active']
    search_fields = ['room_number', 'name']
    list_editable = ['is_active']


@admin.register(RoomLeaderBinding)
class RoomLeaderBindingAdmin(admin.ModelAdmin):
    list_display = ['room', 'leader', 'is_active']
    list_filter = ['is_active']
    search_fields = ['room__room_number', 'leader__name']
    list_editable = ['is_active']
