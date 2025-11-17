# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render
from GroupTag.models import GroupTag
from django.http import HttpResponse
import json
# Create your views here.

def addgrouptag(req):
    if req.method == 'POST' and req.user.is_authenticated() and req.user.username=="admin":
        resp = {}
        tagname = req.POST['tagname']
        searchtags = GroupTag.objects.filter(tagname=tagname)
        if len(searchtags) > 0:
            resp['status_code'] = 0
            resp['msg'] = 'skip, because server system already has this tag.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        else:
            try:
                GroupTag.objects.create(tagname=tagname)
            except Exception:
                resp['status_code'] = -1
                resp['msg'] = 'create group tag failed.'
                return HttpResponse(json.dumps(resp), content_type="application/json")
            resp['status_code'] = 0
            resp['msg'] = 'add group tag successfully.'
            return HttpResponse(json.dumps(resp), content_type="application/json")