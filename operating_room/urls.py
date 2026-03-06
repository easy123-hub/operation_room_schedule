from django.urls import path
from . import views

urlpatterns = [
    path('', views.operating_room_list, name='operating_room_list'),
    path('create/', views.operating_room_create, name='operating_room_create'),
    path('edit/<int:pk>/', views.operating_room_edit, name='operating_room_edit'),
    path('delete/<int:pk>/', views.operating_room_delete, name='operating_room_delete'),
    path('bind-leader/', views.bind_leader, name='bind_leader'),
    path('unbind-leader/<int:pk>/', views.unbind_leader, name='unbind_leader'),
    path('quick-create/', views.quick_create_rooms, name='quick_create_rooms'),
    path('api/list/', views.get_rooms_api, name='rooms_api'),
]
