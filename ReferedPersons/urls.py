from django.conf.urls import url
from django.contrib import admin
import views

app_name='comments'
urlpatterns = [
    url(r'^getGroupReferredobjects/$',views.getGroupReferredobjects,name='getGroupReferredobjects'),
    url(r'^request_ReferredPersons/$',views.request_ReferredPersons,name='request_ReferredPersons'),
]