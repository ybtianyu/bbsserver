# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models
from Group.models import Group
# Create your models here.
class PrivateGroupConfig(models.Model):
    groupid = models.IntegerField() #foreignkey to Group
    viewableTo = models.IntegerField() #foreignkey to Group
