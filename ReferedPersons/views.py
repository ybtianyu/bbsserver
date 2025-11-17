# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render
from django.http import HttpResponseRedirect,HttpResponse
import json
# Create your views here.
from Group.views import isUserGroupMember as isUserGroupMember
from Group.views import isUserGroupAdmin as isUserGroupAdmin
from ReferedPersons.models import ReferredPersons
from ReferedPersons.fun import getGroupReferredobjects as ReferedPersons_getGroupReferredobjects

'''
request_ReferredPersons
请求或创建Ro
groupid
name: Ro name
'''
def request_ReferredPersons(req):
    requsername = req.user.username
    groupid = int(req.POST['groupid'])
    personname = req.POST['name']
    resp = {}
    if isUserGroupAdmin(requsername, groupid) == False:
            resp['status_code'] = -1
            resp['msg'] = 'unauthorized'
            return HttpResponse(json.dumps(resp), content_type="application/json")
    if personname.strip() == '':
            resp['status_code'] = -1
            resp['msg'] = 'request name is empty.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
    personname = personname.strip()  #去掉前后空格
    if isUserGroupAdmin(requsername, groupid):
        try:
            referredpersondb = ReferredPersons.objects.get(groupid=groupid, name=personname)
            referredperson = {}
            referredperson['id'] = referredpersondb.id
            referredperson['name'] = personname
            resp = {}
            resp['status_code'] = 0
            resp['referredperson'] = referredperson
            resp['msg'] = 'get appliable person.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
            print "create referred person " + personname
            referredpersondb = ReferredPersons.objects.create(groupid=groupid, name=personname)
            referredperson = {}
            referredperson['id'] = referredpersondb.id
            referredperson['name'] = personname
            resp = {}
            resp['status_code'] = 0
            resp['referredperson'] = referredperson
            resp['msg'] = 'get created person.'
            return HttpResponse(json.dumps(resp), content_type="application/json")

def getGroupReferredobjects(req):
    if req.method == 'GET':
        groupid = int(req.GET['groupid'])
        if isUserGroupMember(req.user.username, groupid):
            resp = {}
            resp['status_code'] = 0
            resp['gros'] = ReferedPersons_getGroupReferredobjects(groupid)
            return HttpResponse(json.dumps(resp), content_type="application/json")
        else:
            resp = {}
            resp['status_code'] = -1
            resp['msg'] = 'unauthorized'
            return HttpResponse(json.dumps(resp), content_type="application/json")