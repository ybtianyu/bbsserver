from django.conf.urls import url
from django.contrib import admin
import views

urlpatterns = [
    url(r'^postbbs/$', views.postbbs,name='postbbs'),
    url(r'^postvotebbs/$', views.postvotebbs,name='postvotebbs'),
    url(r'^postquestion/$', views.postquestion,name='postquestion'),
    url(r'^closequestion/$', views.closequestion,name='closequestion'),
    #url(r'^getbbslist/$', views.getbbslist,name='getbbslist'),
    #url(r'^getlistwuyetongzhiOnesegFromBasebbsId/(\d+)/(\d+)/$', views.getlistwuyetongzhiOnesegFromBasebbsId,name='getlistwuyetongzhiOnesegFromBasebbsId'),
    #url(r'^getlistwuyetongzhiTop/(\d+)/$', views.getlistwuyetongzhiTop,name='getlistwuyetongzhiTop'),
    url(r'^getHotTopics/(\d+)/$', views.getHotTopics,name='getHotTopics'),
    url(r'^pre_viewdetail/(\d+)/$', views.pre_viewdetail,name='pre_viewdetail'),
    url(r'^getarticledetail/(\d+)/$', views.getarticledetail,name='getarticledetail'),
    url(r'^modifystorydate/$', views.modifystorydate, name='modifystorydate'),
    url(r'^deletestorydate/$', views.deletestorydate, name='deletestorydate'),
    url(r'^attachimages/$', views.attachimages, name='attachimages'),
    url(r'^dianzanarticle/$', views.dianzanarticle,name='dianzanarticle'),
    #url(r'^clearvote/(\d+)/$', views.clearvote,name='clearvote'),
    url(r'^votebbs/$', views.votebbs,name='votebbs'),
    url(r'^modifycontent/(\d+)/$', views.modifycontent,name='modifycontent'),
    #url(r'^getbbsSegfromCache_v1/$', views.getbbsSegfromCache_v1,name='getbbsSegfromCache_v1'), #test
    url(r'^getbbsAdvancedSearchSegDB/(\d+)/$', views.getbbsAdvancedSearchSegDB,name='getbbsAdvancedSearchSegDB'),  
    url(r'^getbbsSeg/(\d+)/$', views.getbbsSeg,name='getbbsSeg'),   
    url(r'^getlatestbbs/(\d+)/$', views.getlatestbbs,name='getlatestbbs'),     
    url(r'^getbbsSeg_v2/(\d+)/$', views.getbbsSeg_v2,name='getbbsSeg_v2'),  # in use of cache
    #url(r'^syncserverbbscache/(\d+)/$', views.syncserverbbscache,name='syncserverbbscache'), # # in use of cache
    #url(r'^updateCache/$', views.updateCache,name='updateCache'),  #test
]