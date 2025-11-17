# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from django.shortcuts import render
from django.http import HttpResponseRedirect,HttpResponse
import json
from GroupTag.models import GroupTag

# Create your views here.
def getallservertags(req):
    if req.method == 'GET':
        resp = {}
        grouptags = []
        grouptags_db = GroupTag.objects.all().values('tagname')
        for tag in grouptags_db:
            grouptags.append(tag)
        resp['status_code'] = 0
        resp['tags'] = grouptags
        return HttpResponse(json.dumps(resp), content_type="application/json")
