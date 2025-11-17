from django.conf.urls import url
from django.contrib import admin
import views
import sys
sys.path.append('../')
import views

urlpatterns = [
    url(r'^postbbs/$', views.webpostbbs,name='webpostbbs'),
#    url(r'^web/getbbslist/$', views.getbbslist,name='getbbslist'),
#    url(r'^web/getlistwuyetongzhi/(\d+)/$', views.getlistwuyetongzhi,name='getlistwuyetongzhi'),
    url(r'^getarticledetail/(\d+)/$', views.webgetarticledetail,name='webgetarticledetail'),
    url(r'^bbsnewpostedit/(\d+)/$', views.webbbsnewpostedit,name='webbbsnewpostedit'),
#    url(r'^web/dianzanarticle/$', views.dianzanarticle,name='dianzanarticle'),
    url(r'^uploadbbsImg/(\d+)/$', views.webuploadbbsImage,name='webuploadbbsImage'),
    url(r'^deletebbsImgs/(\d+)/$', views.webdeletebbsImages,name='webdeletebbsImages'),
    url(r'^login/$', views.weblogin,name='weblogin'),
    url(r'^logout/$', views.weblogout,name='weblogout'),
    url(r'^index/(\d+)/$', views.webindexid,name='webindexid'),
    url(r'^index/$', views.webindex,name='webindex'),
    url(r'^regist/$', views.webregist,name='webregist'),
]