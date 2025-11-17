# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from Group.models import Group
from django.db import models

# Create your models here.
class GroupTag(models.Model):
    tagname = models.CharField(max_length=30)

class GroupTagShip(models.Model):
    group = models.ForeignKey(Group)
    grouptag = models.ForeignKey(GroupTag)