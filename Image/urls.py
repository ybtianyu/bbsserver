from django.conf.urls import url
from django.contrib import admin
import views

urlpatterns = [
    #url(r'^createbbsImage/$', views.createbbsImage,name='createbbsImage'),
    url(r'^deletebbsImages/$', views.deletebbsImages,name='deletebbsImages'),
    url(r'^uploadbbsImage/$', views.uploadbbsImage,name='uploadbbsImage'),
    url(r'^getImages/$', views.getImages,name='getImages'),
    url(r'^getreferredobjects/$', views.getreferredobjects,name='getreferredobjects'),
    url(r'^modifyreferredobjects/$', views.modifyreferredobjects,name='modifyreferredobjects'),    
    #url(r'^sortImages/$', views.sortImages,name='sortImages')
]