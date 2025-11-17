# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models
from django.contrib.auth.models import Permission
from django.contrib.auth.models import User as BaseUser
#from BBS.models import BBS

# Create your models here.
class User(BaseUser):
    token = models.CharField(max_length=30)
    nickname = models.CharField(max_length=30)
    tel = models.CharField(max_length=30)
    #scores = models.CharField(max_length=512, null=True)
    #dianzan = models.ManyToManyField(BBS)
    ''' groups必须为双引号，否则json.loads会失败
    scores = { "groups":[
                    {'groupid':number,
                    'score':number
                    }
                ]
        
            }
    '''
    def __unicode__(self):
        return self.username