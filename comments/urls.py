from django.conf.urls import url
from django.contrib import admin
import views

app_name='comments'
urlpatterns = [
    url(r'^post_toplevel/$',views.post_toplevelcomment,name='post_toplevelcomment'),
    url(r'^post_sublevel/$',views.post_sublevelcomment,name='post_sublevelcomment'),
    url(r'^getcomments/(\d+)/$',views.getcomments,name='getcomments'),
]