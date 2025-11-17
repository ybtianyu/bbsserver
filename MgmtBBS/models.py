# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models
from tinymce.models import HTMLField
from Users.models import User
# Create your models here.
class Mgmt_BBS(models.Model):
    title = models.CharField(max_length=128)
  #  summary = models.CharField(max_length=128, blank=True, null=True)
    content = models.CharField(max_length=128)
    author = models.ForeignKey(User)#('auth.user')
    viewcount = models.IntegerField(null=True)
    createdate = models.DateTimeField(null=True)
    lastupdatedate = models.DateTimeField(null=True)
    viewcount = models.IntegerField(null=True)
    dianzancount = models.IntegerField(null=True)
    
    def __unicode__(self):
        return self.title