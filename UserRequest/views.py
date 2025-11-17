# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render
from UserRequest.models import UserRequest
from Users.models import User
from Group.models import Group
from django.http import HttpResponseRedirect,HttpResponse
import json
import datetime

# Create your views here.
callbackurl_joinGroup = "/group/joingroup/"
REQUESTCODE_JOIN = 1
REQUESTCODE_FRIENDGROUP_VISIT = 2

'''
addJoinGroupRequest
添加用户的请求消息
如果用户已经请求过，则不重复添加
user:请求要加入组的用户的数据库记录
group:请求要加入的组的数据库记录
requesttext:验证信息
'''
def addJoinGroupRequest(user, group, requesttext):
            fromuserid = user.id
            existrequests = UserRequest.objects.filter(fromuserid=user.id, group=group, requestcode=REQUESTCODE_JOIN, isapproved=None)
            if len(existrequests) == 0:
                UserRequest.objects.create(requestdatetime=datetime.datetime.now(), requestcode=REQUESTCODE_JOIN, fromuserid=user.id, group=group, requesttext=requesttext)
            elif len(existrequests) == 1: #更新requesttext
                userrequest = UserRequest.objects.get(fromuserid=user.id, group=group, requestcode=REQUESTCODE_JOIN, isapproved=None)
                userrequest.requesttext += (";" + requesttext)
                userrequest.save()

#def addFriendVisitGroupRequest(user, group, fromgroupid, targetgroupid, biddirectvisit, requesttext):
def addFriendVisitGroupRequest(user, group, fromgroupid, targetgroupid, requesttext):
    fromuserid = user.id
    print "addFriendVisitGroupRequest1111111111111"
    existrequests = UserRequest.objects.filter(requestcode=REQUESTCODE_FRIENDGROUP_VISIT, group=group, fromgroupid=fromgroupid, 
                    targetgroupid=targetgroupid, isapproved=None)
    print "addFriendVisitGroupRequest222222222222"
    if len(existrequests) == 0:
        print "addFriendVisitGroupRequest3333333333"
        UserRequest.objects.create(requestdatetime=datetime.datetime.now(), requestcode=REQUESTCODE_FRIENDGROUP_VISIT, fromuserid=user.id, group=group, fromgroupid=fromgroupid, 
                    targetgroupid=targetgroupid, isapproved=None, requesttext=requesttext)
    elif len(existrequests) == 1:
        print "addFriendVisitGroupRequest44444444444"
        userrequest = UserRequest.objects.get(requestcode=REQUESTCODE_FRIENDGROUP_VISIT, fromuserid=user.id, group=group, fromgroupid=fromgroupid, 
                    targetgroupid=targetgroupid, isapproved=None)
        userrequest.requesttext += (";" + requesttext)
        userrequest.save()
    print "addFriendVisitGroupRequest555555555555"

'''
isrequesthandled
查询用户请求是否已被处理
'''
def isrequesthandled(req):
    if req.method == 'GET' and req.user.is_authenticated():
        requestcode = int(req.GET['requestcode'])
        if requestcode == REQUESTCODE_JOIN:
            fromuser = req.GET['fromuser']
            groupid = int(req.GET['groupid'])
            print "111111111111"
            user = User.objects.get(username=fromuser)
            print "222222222222"
            group = Group.objects.get(id=groupid)
            print "333333333333333"
            userrequest = UserRequest.objects.filter(fromuserid=user.id, group=group, requestcode=REQUESTCODE_JOIN, isapproved=None)
            print "444444444"
            if len(userrequest) > 0:    #有未处理的用户请求
                resp = {}
                resp['status_code'] = 0
                resp['requesthandled'] = False
                return HttpResponse(json.dumps(resp), content_type="application/json") 
            else:
                resp = {}
                resp['status_code'] = 0
                resp['requesthandled'] = True
                return HttpResponse(json.dumps(resp), content_type="application/json")     
        elif requestcode == REQUESTCODE_FRIENDGROUP_VISIT:
            fromuser = req.GET['fromuser']
            fromgroupid = int(req.GET['fromgroupid'])
            groupid = int(req.GET['groupid'])
            targetgroupid = int(req.GET['targetgroupid'])
            #biddirectvisit = True
            #if req.GET['biddirectvisit'] != "true":
            #    biddirectvisit = False
            group = Group.objects.get(id=groupid)
            user = User.objects.get(username=fromuser)
            userrequest = UserRequest.objects.filter(requestcode=REQUESTCODE_FRIENDGROUP_VISIT, fromuserid=user.id, group=group, fromgroupid=fromgroupid, 
                    targetgroupid=targetgroupid, isapproved=None)
            if len(userrequest) > 0:    #有未处理的用户请求
                resp = {}
                resp['status_code'] = 0
                resp['requesthandled'] = False
                return HttpResponse(json.dumps(resp), content_type="application/json") 
            else:
                resp = {}
                resp['status_code'] = 0
                resp['requesthandled'] = True
                return HttpResponse(json.dumps(resp), content_type="application/json")    
