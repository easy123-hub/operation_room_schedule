from django.contrib import admin
from django.urls import path, include
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),
    path('nurse/', include('nurse.urls')),
    path('operating-room/', include('operating_room.urls')),
    path('schedule/', include('schedule.urls')),
    path('', lambda request: redirect('/home/')),
]
