# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from django.db import models
from Group.models import Group
# Create your models here.
#用户发出的请求消息
#当用户发出的加入组的消息时，字段fromgroupid为空
class UserRequest(models.Model):
    requestdatetime = models.DateTimeField()
    fromuserid = models.IntegerField()
    fromgroupid = models.IntegerField(null=True)  #请求把该id的组添加到字段targetgroupid的友邻设置里面
    targetgroupid = models.IntegerField(null=True) #请求访问targetgroupid组
    #fromuserallowvisited  = models.NullBooleanField(null=True)  #True(请求方同意同时能被targetgroupid访问), False(不允许targetgroupid访问请求方)
    #callbackurl = models.CharField(max_length=512, null=True)  #未使用
    group = models.ForeignKey(Group)
    isapproved = models.NullBooleanField(null=True)  #None(未处理), True(已同意), False(已拒绝)
    requestcode = models.IntegerField()  #1(加入组)， 2(申请友邻)
    requesttext = models.CharField(max_length=512, null=True)