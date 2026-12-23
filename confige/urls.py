"""URL configuration for the NDtech Spaza project."""

from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('nano.urls')),
]
