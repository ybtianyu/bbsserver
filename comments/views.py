# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.http import HttpResponseRedirect,HttpResponse, JsonResponse
import json
import datetime
from django.utils.timezone import utc
from django.shortcuts import render,get_object_or_404,redirect
#from blog.models import Post
from comments.models import Comment
from BBS.models import BBS
from django.contrib.auth.models import Permission
from Users.models import User
from .models import Comment
from .forms import CommentForm
from django import forms
import BBS.bbs as bbs
import BBS.cache as cache
import logging  
logging.basicConfig(level=logging.DEBUG,  
                    format='%(asctime)s %(filename)s[line:%(lineno)d] %(levelname)s %(message)s',  
                    datefmt='%a, %d %b %Y %H:%M:%S',  
                    filename='test.log',  
                    filemode='w')
def getcomments(request, bbsid):
    if request.method == 'GET':
        allcomments = [] #all comments about this bbs topic
        db_toplevelcomments = Comment.objects.filter(bbs=bbsid, topcommentid='-1')
        for db_toplevelcomment in db_toplevelcomments:
            comment = {}
            comment['id'] = db_toplevelcomment.id
            comment['comment'] = db_toplevelcomment.content
            comment['replyfrom'] = db_toplevelcomment.replyfrom
            comment['replyto'] = db_toplevelcomment.replyto
            comment['comment_time'] = str(db_toplevelcomment.created_time)[:19]
            commentid=db_toplevelcomment.id
            bbsid = db_toplevelcomment.bbs
            replyfrom = db_toplevelcomment.replyfrom            
            #get comments whose replyto is NOT '-1' of this bbs topic 
            db_replies = Comment.objects.filter(bbs=bbsid).exclude(topcommentid='-1').filter(topcommentid=commentid)
            replies = []
            for db_reply in db_replies:
                reply = {}
                reply['id'] = db_reply.id
                reply['reply'] = db_reply.content
                reply['from'] = db_reply.replyfrom
                reply['to'] = db_reply.replyto
                reply['reply_time'] = str(db_reply.created_time)[:19]
                replies.append(reply)
            comment['replies'] = replies
            allcomments.append(comment)

        resp = {}
        resp['status_code'] = 0
        resp['comments'] = allcomments
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        response["Access-Control-Allow-Origin"] = "*" 
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        response["Access-Control-Max-Age"] = "1000"
        response["Access-Control-Allow-Headers"] = "*"
        #resp = django.core.serializers.serialize("json",resp)
        return response

# Create your views here.
class PostTopCommentForm(forms.Form):
    bbsid = forms.CharField(label='bbsid',max_length=100)
    replyfrom = forms.CharField(label='评论者', max_length=128)
    replyto = forms.CharField(label='回复给', max_length=128)
    content = forms.CharField(label='正文')

def post_toplevelcomment_withMutex(request):
    bbsid = int(request.POST['bbsid'])
    groupid = BBS.objects.filter(id=bbsid).get().groupid
    group = str(groupid)
    '''cache更新的互斥检测'''
    while cache.bbsCache.caches[group].isupdating == True:
        print "bbs::post_toplevelcomment_withMutex:Mutex while 1..."
        logging.info("bbs::post_toplevelcomment_withMutex:Mutex while 1...")
    if cache.bbsCache.caches[group].isupdating == False:
        return post_toplevelcomment(request)
    else:
        while cache.bbsCache.caches[group].isupdating == True:
            print "bbs::post_toplevelcomment_withMutex:Mutex while 2..."
        return post_toplevelcomment(request)

def post_toplevelcomment(request):
    # 这里获取文章内容，没有的话返回404页面
    #post = get_object_or_404(Post,pk=post_pk)
    #优化：从post_toplevelcomment_withMutex传入group
    bbsid = int(request.POST['bbsid'])
    groupid = BBS.objects.filter(id=bbsid).get().groupid
    group = str(groupid)
    logging.info("receive toplevelcomment request")
    if request.method == 'POST':
        resp = {}
        form = PostTopCommentForm(request.POST)
        if form.is_valid():# and req.user.is_authenticated():
            print "form is valid"
            bbsid = int(form.cleaned_data['bbsid'])
            replyfrom = form.cleaned_data['replyfrom']
            replyto =  form.cleaned_data['replyto']
            content = form.cleaned_data['content']
            print bbsid
            
            try:
                bbsJudge = BBS.objects.filter(id=bbsid).get().id
            except:
                print "exception: given bbsid is invalid"
                resp['status_code'] = -1
                resp['msg'] = 'given bbsid is invalid'
                return HttpResponse(json.dumps(resp), content_type="application/json")
            
            createdate =datetime.datetime.now()
            topcommentid = '-1'
            print bbsid
            print content
            print replyfrom
            print replyto
            bbsinstance = BBS.objects.filter(id=bbsid).get()
            comment = Comment(bbs=bbsinstance, content=content, replyfrom=replyfrom, replyto=replyto, topcommentid=topcommentid, created_time=createdate)
            comment.save()
            print "comment is saved in db"
            bbsinstance.ncomments += 1
            bbsinstance.lastupdatedate = str(createdate)
            bbsinstance.lastupdateuser = replyfrom
            bbsinstance.save()
            '''
            按最后更新时间排序的cache数据跟踪
            '''
            group = str(bbsinstance.groupid)
            resp['status_code'] = 0
            resp['msg'] = 'creat in database comment success'
            return HttpResponse(json.dumps(resp), content_type="application/json")


class PostSubCommentForm(forms.Form):
    bbsid = forms.CharField(label='bbsid',max_length=100)
    replyfrom = forms.CharField(label='回复者', max_length=128)
    replyto = forms.CharField(label='回复给', max_length=128)
    topcommentid = forms.CharField(label='顶层回复commentID',max_length=100)
    content = forms.CharField(label='正文')

def post_sublevelcomment_withMutex(request):
    bbsid = int(request.POST['bbsid'])
    groupid = BBS.objects.filter(id=bbsid).get().groupid
    group = str(groupid)
    '''cache更新的互斥检测'''
    while cache.bbsCache.caches[group].isupdating == True:
        print "bbs::post_sublevelcomment_withMutex:Mutex while 1..."
    if cache.bbsCache.caches[group].isupdating == False:
        return post_sublevelcomment(request)
    else:
        while cache.bbsCache.caches[group].isupdating == True:
            print "bbs::post_sublevelcomment_withMutex:Mutex while 2..."
        return post_sublevelcomment(request)

def post_sublevelcomment(request):
    # 这里获取文章内容，没有的话返回404页面
    #post = get_object_or_404(Post,pk=post_pk)
    #优化：从post_toplevelcomment_withMutex传入group
    bbsid = int(request.POST['bbsid'])
    groupid = BBS.objects.filter(id=bbsid).get().groupid
    group = str(groupid)
    '''
    计数器加1，完成后要将计数器减1
    '''
    if request.method == 'POST':
        resp = {}
        form = PostSubCommentForm(request.POST)
        if form.is_valid():# and req.user.is_authenticated():
            print "form is valid"
            bbsid = int(form.cleaned_data['bbsid'])
            replyfrom = form.cleaned_data['replyfrom']
            replyto = form.cleaned_data['replyto']
            topcommentid = form.cleaned_data['topcommentid']
            content = form.cleaned_data['content']
            print bbsid
            print topcommentid
            print replyfrom
            print replyto
            print content
            try:
                bbsJudge = BBS.objects.filter(id=bbsid).get().id  # bbs id is valid
                commentJudge=Comment.objects.filter(id=topcommentid).get().id   #topcommentid is valid
            except:
                print "exception: given bbsid or topcommentid is invalid"
                resp['status_code'] = -1
                resp['msg'] = 'given bbsid is invalid'
                return HttpResponse(json.dumps(resp), content_type="application/json")
            '''Lock'''
            createdate =datetime.datetime.now()
            bbsinstance = BBS.objects.filter(id=bbsid).get()
            comment = Comment(bbs=bbsinstance, content=content, replyfrom=replyfrom, replyto=replyto, topcommentid=topcommentid, created_time=createdate)
            comment.save()
            print "comment is saved in db"
            bbsinstance.ncomments += 1
            bbsinstance.lastupdatedate = str(createdate)
            bbsinstance.lastupdateuser = replyfrom
            bbsinstance.save()
            '''
            按最后更新时间排序的cache数据跟踪
            '''
            group = str(bbsinstance.groupid)
            resp['status_code'] = 0
            resp['msg'] = 'creat post in database comment success'
            return HttpResponse(json.dumps(resp), content_type="application/json")