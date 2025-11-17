# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models
from BBS.models import BBS
# Create your models here.
class Comment(models.Model):
    name=models.CharField(max_length=100,) # to delete
    text=models.TextField(null=True) # to delete
    email=models.CharField(max_length=255, null=True) # to delete
    url=models.URLField(blank=True, null=True) # to delete
    content=models.TextField()
    created_time=models.DateTimeField() #auto_now_add=True
    bbs=models.ForeignKey(BBS) #('BBS.bbs')
    replyto=models.CharField(max_length=100)
    replyfrom=models.CharField(max_length=100)
    topcommentid=models.CharField(max_length=100) # '-1': top level comment itself

def __str__(self):
    return self.text[:20]