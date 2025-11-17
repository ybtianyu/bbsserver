"""district URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/1.11/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  url(r'^$', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  url(r'^$', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.conf.urls import url, include
    2. Add a URL to urlpatterns:  url(r'^blog/', include('blog.urls'))
"""
from django.conf.urls import url, include
from django.conf.urls.static import static
from django.conf import settings
from django.contrib import admin
import views

urlpatterns = [
    url(r'^admin/', admin.site.urls),
    url(r'^adminop/', include('adminop.urls', namespace='adminop')),
    url(r'^user/', include('Users.urls', namespace='user')),
    url(r'^group/', include('Group.urls', namespace='group')),
    url(r'^ro/', include('ReferedPersons.urls', namespace='ro')),
    url(r'^grouptag/', include('GroupTag.urls', namespace='grouptag')),
    url(r'^userrequest/', include('UserRequest.urls', namespace='userrequest')),
    url(r'^bbs/', include('BBS.urls', namespace='bbs')),
    url(r'^comments/',include('comments.urls', namespace='comments')),
    url(r'^image/', include('Image.urls', namespace='image')),
  #  url(r'(?P<path>.*)$', 'django.views.static.serve',{'document_root':'E:/ionic/server/district/img/'}),
    
    url(r'^web/', include('Web.urls', namespace='web')),
    url(r'^test', views.test, name="test"),
    url(r'^download/',views.download,name="download"),
    url(r'^getspringfestival/',views.getspringfestival,name="getspringfestival"),
    #url(r'^tinymce/', include('tinymce.urls')),
] #+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

import os
serverDir = os.getcwd() + '/' #'E:/ionic/server/district/'
imgDir = serverDir + 'img/'
imgSysDir = serverDir + 'img_system/'
urlpatterns += static(r'img/', document_root=imgDir)
urlpatterns += static(r'img_system/', document_root=imgSysDir)