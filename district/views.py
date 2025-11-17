# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render, render_to_response
from django import forms
import datetime
import math
from django.utils.timezone import utc
import json
import django.core.serializers
from django.http import HttpResponseRedirect,HttpResponse
from BBS.models import BBS
from Users.views import commonGroupName
from Group.models import Group
from django.db import models
from dynamic_model import *
import BBS.cache as cache
#from BBS.views import hotTopics
# Create your views here.

'''
import sys
sys.path.append('../User/')
import models
'''

import threading
import time

counter = 0
mutex = threading.Lock()
testcount = 0
 
class MyThread(threading.Thread):
    def __init__(self):
        threading.Thread.__init__(self)
 
    def run(self):
        global counter, mutex
        time.sleep(1);
        if mutex.acquire():
            counter += 1
            print "I am %s, set counter:%s" % (self.name, counter)
            mutex.release()

def test(req):
    global testcount
    testcount += 1
    print testcount
    return HttpResponse("test done")
def download(request):
    ndownloads = 0
    downloads_rec = ""
    rec_prefix = 'downloads='
    with open("apk/downloads.txt", 'r+') as fdownloads:
        downloads_rec = fdownloads.read()
        if downloads_rec != "":
            #print downloads_rec[len(rec_prefix) : len(downloads_rec)]
            ndownloads = int(downloads_rec[len(rec_prefix) : len(downloads_rec)])
        else:
            ndownloads = 0
    ndownloads += 1
    with open("apk/downloads.txt", 'r+') as fdownloads:
        fdownloads.write(rec_prefix + str(ndownloads))

    import os
    apkname = "YouAndMe.apk"
    apkpath = "apk" + os.path.sep + apkname
    file = open(apkpath, 'rb')
    response = HttpResponse(file)
    response['Content-Type'] = 'application/octet-stream' #设置头信息，告诉浏览器这是个文件
    response['Content-Disposition'] = 'attachment;filename=' + apkname
    file.close()
    print 'downloading ' + apkpath + ". It is the " + str(ndownloads) + "th download"
    return response

def getspringfestival(req):
    resp = {}
    isSpringFestival = False
    springfestivalDates = {
            #'2023':["2022-01-15 00:00:00", "2023-02-10 23:59:59"],
            '2023':["2023-01-22 00:00:00", "2023-02-05 23:59:59"]
    }
    today = str(datetime.datetime.now())[:19]
    yearnow = today[:4]
    monthnow = today[5:7]
    daynow = today[8:10]
    festivalBeginningDate = springfestivalDates[yearnow][0]
    festivalFinishingDate = springfestivalDates[yearnow][1]
    festivalBeginningmonth = festivalBeginningDate[5:7]
    festivalBeginningday = festivalBeginningDate[8:10]
    if today >= festivalBeginningDate and today <= festivalFinishingDate:
        isSpringFestival = True
    resp['isSpringFestival'] = isSpringFestival
    resp['springFestivalDate'] = festivalBeginningDate
    return HttpResponse(json.dumps(resp), content_type="application/json")  
    


def initCaches():
    print "CreateCache............"
    '''
    for i in range(0, 2):
        my_thread = MyThread()
        my_thread.start()
    '''
    cache.bbsCache.initCaches()
    
def createCommonGroup():
    commongroup = Group.objects.filter(name=commonGroupName)
    if len(commongroup) > 0:
        return
    elif len(commongroup) == 0:
        Group.objects.create(name="common", zone="", joinApprove=0, isprivate=True)

'''2022.10.30
initCaches commented out because cache is not applied.'''
#initCaches()    
#hotTopics.updateHotTopics()


#from flow.model.dynamic_model import install, create_model1
def newflow(request):
    fields = {}
    fields['type'] = models.CharField(max_length=100)
    '''
    fields = {
           'type': models.CharField(max_length=100),
           'category': models.CharField(max_length=1024),
           'title': models.CharField(max_length=10240),
           'answer': models.CharField(max_length=200),
           '__str__': lambda self: '%s %s %s %s' % (self.type, self.category, self.title, self.answer),
    }
    
    options = {}
    options['ordering'] = ['type']
    options['verbose_name'] = 'valued customer'
    '''
#    options = {   'ordering': ['type', 'category', 'title', 'answer'],   'verbose_name': 'valued customer',}
#    custom_model = create_model1('testt', fields, options=None, app_label='flow', module='flow.models')
#    install(custom_model)  
