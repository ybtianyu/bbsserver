# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from BBS.models import BBS
from Users.models import User
from Group.models import Group
from userscore.models import UserScore, UserExitScore
from django.shortcuts import render

class AddUserScoreException(Exception):
    pass
class RemoveUserScoreException(Exception):
    pass
class CreateUserGroupScoreException(Exception):
    pass
# Create your views here.
def addQuestionScore(whoanswers, questionid, nInc):
    print "***************"
    print questionid
    user = User.objects.filter(username=whoanswers).get()
    if len(User.objects.filter(username=whoanswers)) == 0:
        raise Exception
    print "addQuestionScore" + user.username
    bbsinstance = BBS.objects.filter(id=questionid).get()
    groupid = bbsinstance.groupid
    print "addQuestionScore" + str(groupid)
    print "addQuestionScore" + str(nInc)
    return addUserGroupScore(whoanswers, groupid, nInc)

def addUserGroupScore(username, groupid, nInc):
    user = User.objects.get(username=username)
    group = Group.objects.get(id=groupid)
    try:
        ugscore = UserScore.objects.get(user=user, group=group)
        print "ugscore.score=" + str(ugscore.score)
        ugscore.score += nInc
        print ugscore.score
        ugscore.save()
    except Exception:
        print "AddUserScoreException!!!"
        raise AddUserScoreException

def removeUserGroupScore(username, groupid):
    user = User.objects.get(username=username)
    group = Group.objects.get(id=groupid)
    try:
        ugscore = UserScore.objects.get(user=user, group=group)
        if ugscore.score != 0:
            __backupUserGroupScore(ugscore)
        ugscore.delete()
        print "removed success"
    except Exception, e:
        print "RemoveUserScoreException"
        print e
        raise RemoveUserScoreException
def __backupUserGroupScore(ugscore):
    try:
        bakugscore = UserExitScore.objects.get(user=ugscore.user, group=ugscore.group)
        bakugscore.score = ugscore.score
        bakugscore.save()
    except Exception:
        bakugscore = UserExitScore.objects.create(user=ugscore.user, group=ugscore.group, score=ugscore.score)

def createUserGroupScore(username, groupid):
    try:
        user = User.objects.get(username=username)
        group = Group.objects.get(id=groupid)
        score = 0
        '''查询使用备份的积分'''
        if len(UserExitScore.objects.filter(user=user, group=group)) > 0:
            score = UserExitScore.objects.get(user=user, group=group).score
        UserScore.objects.create(user=user, group=group, score=score)
    except Exception:
        raise CreateUserGroupScoreException

'''
判断username的积分里面是否包含groupid组的积分
userscores:json
groupid:int
'''
def hasGroupScore(userscores, groupid):
    userscores = userscores['groups']
    for score in userscores:
        if groupid == score['groupid']:
            return True
    return False