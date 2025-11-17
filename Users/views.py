# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from Users.models import User
from Group.models import Group
from django.shortcuts import render, render_to_response
from django import forms
import datetime
import math
from django.utils.timezone import utc
import json
import django.core.serializers
from django.http import HttpResponseRedirect,HttpResponse
from django.contrib import auth
from rest_framework.permissions import AllowAny, IsAuthenticatedOrReadOnly, IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth.decorators import login_required
from django.contrib.auth.backends import ModelBackend  
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import authenticate
#from robot.api.logger import console
from rest_framework.authtoken.models import Token
#from TokenAuthentication import ExpiringTokenAuthentication
from django.shortcuts import render
from BBS.models import BBS
from Group.models import Group
from Group.views import isUserGroupAdmin as isUserGroupAdmin
from Group.views import isUserGroupMember as isUserGroupMember
from Group.views import getUserGroupScore_silence as getUserGroupScore_silence
from UserRequest.models import UserRequest

commonGroupName = "common"
'''
  logReg
'''
class UserPwdForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)
    password = forms.CharField(label='密__码',widget=forms.PasswordInput())

class UserTokenForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)
    token = forms.CharField(label='令牌',max_length=100)
	
class UserLogoutForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)

# Create your views here.
#@csrf_protect
def register(req):
    Method = req.method
    resp = {}
    if Method == 'POST':
        #如果有post提交的动作，就将post中的数据赋值给uf，供该函数使用
        uf = UserPwdForm(req.POST)
        if uf.is_valid():
            username = uf.cleaned_data['username']
            password = uf.cleaned_data['password']
            print req.POST
            try:
                registJudge = User.objects.filter(username=username).get().username
                resp['status_code'] = -1
                resp['msg'] = 'user already exist'
                return HttpResponse(json.dumps(resp), content_type="application/json")
            except :
                if createBBSUser(username=username, password=password):
                    resp['status_code'] = 0
                    resp['msg'] = 'create user ' + username + ' successfully'
                    return HttpResponse(json.dumps(resp), content_type="application/json")
    else:
        uf = UserPwdForm()
    #return render_to_response('regist.html',{'uf':uf,'Method':Method})
    return render(req,'regist.html',{'uf':uf,'Method':Method})

'''
创建用户，并且把用户添加到公共组
'''	
def createBBSUser(username, password):
    try:
        user = User.objects.create_user(username=username, password=password)
        return True
        '''
        公共组
        if user:
            commongroup = Group.objects.filter(name=commonGroupName).get()
            addUsertoGroup(user, commongroup) #把新建用户添加到公共组
            return True
        return False
        '''
    except Exception:
        return False

def logout(req):
    print req.session.keys()
    if req.method == 'POST':
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = "logout"
        auth.logout(req)
        req.session.clear()
        return HttpResponse(json.dumps(resp), content_type="application/json")



#@api_view(['POST'])
#@permission_classes((IsAuthenticated, ))
def login(req):
    #print "req.headers="
    #print req.META.get("header key")
    #print req.POST
    print req.session.keys()
    #print req.META
    
    #print req.session['_auth_user_hash']
    #print req.session['_auth_user_id']
    #print req.session['_auth_user_backend']
    print "lllllllllllllllllllll"
    print req.method
    ''' test
    resp = {}
    if req.session.test_cookie_worked():
        request.session.delete_test_cookie()
        resp['status_code'] = 0
        print "You're logged in."
        return HttpResponse(json.dumps(resp), content_type="application/json")
    else:
        print "Please enable cookies and try again."
        resp['status_code'] = -1
        return HttpResponse(json.dumps(resp), content_type="application/json")
    '''
    if req.method == 'OPTIONS':
        print "2222222222222222222"
        response = HttpResponse(json.dumps({"msg":"options response"}), content_type="application/json")
        response["Access-Control-Allow-Origin"] = "*" 
        response["Access-Control-Expose-Headers"] = "*" 
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        return response
    if req.method == 'POST':
        resp = {}
        '''
        login by password
        '''
        if req.POST.has_key('password'):
            pwdf = UserPwdForm(req.POST)
            if pwdf.is_valid():
                print "login::password validate"
                username = pwdf.cleaned_data['username']
                password = pwdf.cleaned_data['password']
                print "MD5 password=" + password
                user = authenticate(username = username,password = password)
                if user is not None:
                    auth.login(req,user)
                    #token = default_token_generator.make_token(user)
                    token, created = Token.objects.get_or_create(user=user)    # create token in table authentoken_token
                    '''save session
                    '''
                    #req.session['username'] = username
                    # session不保存token。 使用sessionid
                    #req.session['token'] = token 
                    resp['status_code'] = 0
                    resp['msg'] = "authenticate success"
                    resp['token'] = token.key
                    print req.user
                    print "token:" + token.key
                    #req.session['bag5a2npo14cte980gik3zrz8yrzeblt'] = username

                else:
                    resp['status_code'] = -1
                    resp['msg'] = 'authenticate failed'
                response = HttpResponse(json.dumps(resp), content_type="application/json")
            #    response.set_cookie('token',token.key)
                #response.set_cookie('sessionid', "sessionid")
                response["Access-Control-Allow-Origin"] = "*" 
                response["Access-Control-Expose-Headers"] = "*" 
                response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
                response["Access-Control-Max-Age"] = "1000"
                response["Access-Control-Allow-Headers"] = "*"
                response["Access-Control-Allow-Credentials"] = True
                print response._headers
                return response
            else:
                resp['status_code'] = -1
                resp['username'] = str(req.user)
                resp['msg'] = "username or password is null"
                response = HttpResponse(json.dumps(resp), content_type="application/json")
                response["Access-Control-Allow-Origin"] = "*" 
                response["Access-Control-Expose-Headers"] = "*" 
                response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
                response["Access-Control-Max-Age"] = "1000"
                response["Access-Control-Allow-Headers"] = "Content-Type, Access-Control-Allow-Headers, Authorization, Cookie, X-Requested-With"
                response["Access-Control-Allow-Credentials"] = True
                return response
        else:
            print req.user , req.user.id, req.user.is_authenticated()
            if req.user.is_authenticated():
                resp['status_code'] = 0
                resp['username'] = str(req.user)
                response = HttpResponse(json.dumps(resp), content_type="application/json")
                response["Access-Control-Allow-Origin"] = "*" 
                response["Access-Control-Expose-Headers"] = "*" 
                response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
                response["Access-Control-Max-Age"] = "1000"
                response["Access-Control-Allow-Headers"] = "Content-Type, Access-Control-Allow-Headers, Authorization, Cookie, X-Requested-With"
                response["Access-Control-Allow-Credentials"] = True
                return response
            else:
                resp['status_code'] = -1
                resp['msg'] = "AnonymousUser"
                response = HttpResponse(json.dumps(resp), content_type="application/json")
                response["Access-Control-Allow-Origin"] = "*" 
                response["Access-Control-Expose-Headers"] = "*" 
                response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
                response["Access-Control-Max-Age"] = "1000"
                response["Access-Control-Allow-Headers"] = "Content-Type, Access-Control-Allow-Headers, Authorization, Cookie, X-Requested-With"
                response["Access-Control-Allow-Credentials"] = True
                return response
    else:
        print "zzzzzzzzzzzzzzzzz"

    #return render_to_response('login.html',{'uf':uf})
	#return render(req,'login.html',{'uf':uf})

def getuserbasic(req):
    username = req.GET['username']
    '''to do 安全性检查'''
    if req.user.is_authenticated():
        user_db = User.objects.get(username=username)
        msg = {}
        msg['username'] = user_db.username
        msg['nickname'] = user_db.nickname
        msg['tel'] = user_db.tel
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = msg
        return HttpResponse(json.dumps(resp), content_type="application/json")        

def getmyuserbasic(req):
    username = req.user.username
    if req.user.is_authenticated():
        user_db = User.objects.get(username=username)
        msg = {}
        msg['username'] = user_db.username
        msg['nickname'] = user_db.nickname
        msg['tel'] = user_db.tel
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = msg
        return HttpResponse(json.dumps(resp), content_type="application/json")      

def getgroupuserinfo(req):
    groupid =int(req.GET['groupid'])
    username = req.GET['username']
    requsername =req.user.username
    '''to do 权限验证
    验证requsername有权限访问groupid组
    '''
    #print groupid
    print "Users::getgroupuserinfo   view info of user " + username
    #print req.user.is_authenticated()
    #print isUserGroupMember(username, groupid)
    isprivate = Group.objects.get(id=groupid).isprivate
    if isprivate == False or (req.user.is_authenticated() and isUserGroupMember(username, groupid)):        
        user_db = User.objects.get(username=username)
        msg = {}
        msg['username'] = user_db.username
        msg['nickname'] = user_db.nickname
        msg['tel'] = user_db.tel
        msg['groupid'] = groupid
        score = getUserGroupScore_silence(username, groupid)
        msg['score'] = score
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = msg
        return HttpResponse(json.dumps(resp), content_type="application/json")   

def amiadmin(req):
    if req.method == 'GET':
        groupid = req.GET['groupid']
        username = req.user.username
        from Group.views import isUserGroupAdmin
        resp = {}
        resp['status_code'] = 0
        resp['isadmin'] = isUserGroupAdmin(username, groupid)
        return HttpResponse(json.dumps(resp), content_type="application/json")  

def modifyuserinfo(req):
    nickname = req.POST['nickname']
    tel = req.POST['tel']
    username = req.user.username
    userid = User.objects.get(username=username).id
    ret = update_nickname(userid, nickname=nickname, tel=tel)
    if ret == 0:
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = 'user info modified successfully.'
        return HttpResponse(json.dumps(resp), content_type="application/json")        
    else:
        resp = {}
        resp['status_code'] = -1
        resp['msg'] = 'user info is not modified.'
        return HttpResponse(json.dumps(resp), content_type="application/json")        

def changepassword(req):
    if req.method == 'POST' and req.user.is_authenticated():
        resp = {}
        new_password = req.POST['new_password']
        old_password = req.POST['password']
        username = req.user.username
        try:
            '''校验原密码'''
            checkuser = authenticate(username = username,password = old_password)
            if checkuser is None:
                resp['status_code'] = -1
                resp['msg'] = 'input wrong password'
                return HttpResponse(json.dumps(resp), content_type="application/json") 
            user = User.objects.get(username=username)
            user.set_password(new_password)
            user.save()
            resp['status_code'] = 0
            resp['msg'] = 'password is changed successfully'
            return HttpResponse(json.dumps(resp), content_type="application/json")  
        except Exception:
            resp['status_code'] = -1
            resp['msg'] = 'operation failed'
            return HttpResponse(json.dumps(resp), content_type="application/json")              

def update_nickname(userid, nickname="", tel="0"):
    db_user = User.objects.get(id=userid)
    if nickname == "" and tel == "0":
        return 1
    db_user.nickname = nickname
    db_user.tel = tel
    db_user.save()
    return 0

'''
to do:安全控制
'''
def searchname(req):
    if req.method == 'GET':
        name = req.GET['name']
        users1_by_nickname = User.objects.filter(nickname__icontains=name).values('id','username','nickname')
        users2_by_username = User.objects.filter(username__icontains=name).values('id','username','nickname')
        users1 = [x for x in users1_by_nickname]
        users2 = [x for x in users2_by_username]
        #users1 = [{'id':1},{'id':2},{'id':3}]
        #users2 = [{'id':3},{'id':4},{'id':1}]
        user2_duplicate_idx = []
        for j in range(len(users2)) :
            for i in range(len(users1)):
                if users1[i]['id'] == users2[j]['id']:
                    user2_duplicate_idx.append(j)
        user2_duplicate_idx.reverse()  #下标从大到小排列
        for dupidx in user2_duplicate_idx:
            del users2[dupidx]
        users = users1 + users2
        resp = {}
        resp['status_code'] = 0
        resp['data'] = users
        return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
获取待用户处理的请求消息
'''
def getnewrequest(req):
    if req.method == 'GET' and req.user.is_authenticated():
        username = req.user.username
        user = User.objects.get(username=username)
        groups = user.groups.all().values('id')
        admingroups = [] #用户在这些组里的角色是组管理员
        for group in groups:
            #group_db = Group.objects.get(id=group['id'])
            if isUserGroupAdmin(username, group['id']):
                count = len(UserRequest.objects.filter(group_id=group['id'], isapproved=None)) #未处理的消息个数
                admingroups.append(
                    {
                        'groupid':group['id'],
                        'requestcnt':count
                    }
                )

        resp = {}

        resp['status_code'] = 0
        resp['data'] = admingroups
        return HttpResponse(json.dumps(resp), content_type="application/json") 
