# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models
from django.contrib.auth.models import Group as BaseGroup
from Users.models import User
from ReferedPersons.models import ReferredPersons
#from UserRequest.models import UserRequest
# Create your models here.
class Group(BaseGroup):
    gpname = models.CharField(max_length=30)
    joinApprove = models.IntegerField()  #保留字段 0：1
    zone = models.CharField(max_length=30)
    isprivate = models.BooleanField()
    admin = models.ManyToManyField(User)
    referredpersons = models.ManyToManyField(to=ReferredPersons, related_name='referredpersons')
    #groupTags = models.ManyToManyField(GroupTag)#, through='GroupTagShip')
    #usermessages = models.ForeignKey(UserRequest)
    #viewableByGroup = models.ManyToManyField("self")
    '''
    joinApprove:
      0:加入组不需要审核批准
      1:加入组需要审核批准
    '''    
'''
class GroupTagShip(models.Model):
  group = models.ForeignKey(Group)
  tag = models.ForeignKey(GroupTag)
'''