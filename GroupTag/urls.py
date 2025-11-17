from django.conf.urls import url
from django.contrib import admin
import views

urlpatterns = [
    url(r'^getallservertags/$', views.getallservertags,name='getallservertags'),
]