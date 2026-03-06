from django.urls import path
from . import views

urlpatterns = [
    path('', views.nurse_list, name='nurse_list'),
    path('groups/', views.nurse_group_list, name='nurse_group_list'),
    path('create/', views.nurse_create, name='nurse_create'),
    path('edit/<int:pk>/', views.nurse_edit, name='nurse_edit'),
    path('delete/<int:pk>/', views.nurse_delete, name='nurse_delete'),
    path('group/create/', views.nurse_group_create, name='nurse_group_create'),
    path('group/delete/<int:pk>/', views.nurse_group_delete, name='nurse_group_delete'),
    path('api/by-group/', views.get_nurses_by_group, name='nurses_by_group'),
    path('api/all/', views.get_all_active_nurses, name='all_active_nurses'),
]
