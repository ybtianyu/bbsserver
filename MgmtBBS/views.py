# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render, render_to_response
import json
import sys
sys.path.append('../')
from django import forms
from tinymce.models import HTMLField
import BBS.bbs as bbs
# Create your views here.
def getarticledetail(req, id): 
    print "Web_views::getarticledetail"
    data = bbs.getarticledetail(req, id) #JsonResponse
    json_data = json.loads(data.content)
    #print json.loads(json_data)
    if json_data['status_code'] == 0:
        title = json_data['info']['title']
        content = json_data['info']['content']
        createdate = json_data['info']['createdate']
        viewcount = json_data['info']['viewcount']
        return render_to_response('bbsdetail.html',{'title':title,'content':content,'createdate':createdate,'viewcount':viewcount})
		
def bbsnewpostedit(req):
    print "Web_views::bbsnewpostedit"
    return render_to_response('bbs-new-post-edit.html')
	
class WebPostForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)
    title = forms.CharField(label='标题', max_length=128)
    content = forms.CharField(label='正文')#HTMLField()
	
def postbbs(req):
    print "Web_views::postbbs"
    form = WebPostForm(req.POST)
    if form.is_valid():
        print "valid Webform"
        print req.POST
    else:
        print "invalid Webform"
    title = form.cleaned_data['title']
    content = form.cleaned_data['content']
    username = form.cleaned_data['username']
    print title
    print content
    print username
    return bbs.postbbs(req)