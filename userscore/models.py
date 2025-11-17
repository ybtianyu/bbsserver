# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from Users.models import User
from Group.models import Group
from django.db import models

# Create your models here.
class UserScore(models.Model):
    user = models.ForeignKey(User)
    group = models.ForeignKey(Group)
    score = models.IntegerField()

class UserExitScore(models.Model):
    user = models.ForeignKey(User)
    group = models.ForeignKey(Group)
    score = models.IntegerField()

'''
UserScore记录用户在组内的积分
如果用户退出组，则删除UserScore记录，同时把用户积分保存在UserExitScore里，
用户重新加入组时，将UserExitScore里的积分赋值给UserScore里的新建记录

'''