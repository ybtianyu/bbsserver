# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.db import models
from Users.models import User
from Image.models import Image
# Create your models here.
class BBS(models.Model):
    title = models.CharField(max_length=128)
  #  summary = models.CharField(max_length=128, blank=True, null=True)
    content = models.TextField(null=True)
    author = models.ForeignKey(to=User, related_name='author')
    createdate = models.DateTimeField()
    storydate = models.DateTimeField(null=True)
    storyampm = models.IntegerField(null=True)
    title_modified_dates = models.TextField(null=True)
    content_modified_dates = models.TextField(null=True)
    lastupdatedate = models.DateTimeField(null=True)
    lastupdateuser = models.TextField(null=True)
    viewcount = models.IntegerField()
    dianzancount = models.IntegerField()
    dianzan = models.ManyToManyField(to=User, related_name="dianzan")
    groupid = models.IntegerField()
    ncomments = models.IntegerField()
    images = models.ManyToManyField(to=Image, related_name="images")
    question_issolved = models.IntegerField(null=True) # null:1:0
    question_answerid = models.IntegerField(null=True)
    question_resolvedby = models.ManyToManyField(to=User, related_name='question_resolvedby')
    vote_members = models.TextField(null=True)
    vote_options = models.TextField(null=True)
    vote_rlt = models.TextField(null=True)

    def __unicode__(self):
        return self.title

'''
vote_members:
      {
        'groups':[
          {
            'groupid':0,
            'exclude':[]
          },
          {
            'groupid':1,
            'exclude':[]
          }
        ]
      }
'''
from Users.models import User
def is_user_in_vote_members(userid, vote_members):
    vote_groups = vote_members['groups']
    user = User.objects.get(id=userid)
    for vote_group in vote_groups:
        groupid = vote_group['groupid']
        exclude = vote_group['exclude']
        if userid in exclude:
            return False
        usergroups = [group['id'] for group in user.groups.values('id')]
        if groupid in usergroups:
            return True
    return False
