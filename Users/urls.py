from django.conf.urls import url
from django.contrib import admin
import views

urlpatterns = [
    url(r'^login/$', views.login,name='login'),
    url(r'^logout/$', views.logout,name='logout'),
    url(r'^register/$', views.register,name='register'),
    url(r'^getuserbasic/$', views.getuserbasic,name='getuserbasic'),
    url(r'^getmyuserbasic/$', views.getmyuserbasic,name='getmyuserbasic'),    
    url(r'^getgroupuserinfo/$', views.getgroupuserinfo,name='getgroupuserinfo'),
    url(r'^modifyuserinfo/$', views.modifyuserinfo,name='modify_userinfo'),
    url(r'^changepassword/$', views.changepassword,name='changepassword'),
    url(r'^searchname/$', views.searchname,name='searchname'),
    #url(r'^amiadmin/$', views.amiadmin,name='amiadmin'),
    url(r'^getnewrequest/$', views.getnewrequest,name='getnewrequest'),
]