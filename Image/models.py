# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import datetime
import os
from django.db import models
from ReferedPersons.models import ReferredPersons
tmpeditdir = "tmp\\edit\\"

# user_directory_path is defined by internal python library 
'''
def user_directory_path(instance, filename): 
    print "Enter Image.user_directory_path"
    path = "{0}/{1}/{2}".format("img", instance.user.id, filename)
    print path
    return path
'''
def upload_to(instance, filename):
    path = makeImgpath(instance.userid, str(datetime.datetime.now()), filename)
    print path
    return makeImgpath(instance.userid, str(datetime.datetime.now()), filename)

# Create your models here.
class Image(models.Model):
    img = models.ImageField(upload_to=upload_to) # upload_to指定图片上传的途径，如果不存在则自动创建
    imgfilename = models.TextField()
    #authorname = models.TextField() # to delete
    userid = models.IntegerField() 
    bbsid = models.IntegerField()
    groupid = models.IntegerField()
    date = models.DateTimeField()
    location = models.TextField(null=True)
    ros = models.ManyToManyField(to=ReferredPersons, related_name="ro")
    pre =  models.IntegerField()
    next =  models.IntegerField()

def makeImgpath(userid, strdt, filename):
    return "img/" + str(userid) + '/' + strdt[:7] + "/" + filename
