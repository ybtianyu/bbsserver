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
from django.db import models
# Create your views here.

'''
import sys
sys.path.append('../User/')
import models
'''
#from flow.model.dynamic_model import install, create_model1
def newflow(request):
    fields = {
           'type': models.CharField(max_length=100),
           'category': models.CharField(max_length=1024),
           'title': models.CharField(max_length=10240),
           'answer': models.CharField(max_length=200),
           '__str__': lambda self: '%s %s %s %s' % (self.type, self.category, self.title, self.answer),
    }
    options = {   'ordering': ['type', 'category', 'title', 'answer'],   'verbose_name': 'valued customer',}
    custom_model = create_model1('testt', fields, options=options, app_label='flow', module='flow.models')
    install(custom_model)  
