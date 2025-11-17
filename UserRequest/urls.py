from django.conf.urls import url
from django.contrib import admin
import views

urlpatterns = [
    url(r'^isrequesthandled/$', views.isrequesthandled,name='isrequesthandled'),
]