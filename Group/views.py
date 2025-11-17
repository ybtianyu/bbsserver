# -*- coding: utf-8 -*-
from __future__ import unicode_literals

import datetime
from django.shortcuts import render
from Group.models import Group
from GroupTag.models import GroupTag
from PrivateGroupConfig.models import PrivateGroupConfig
from BBS.models import BBS
from Users.models import User
from GroupTag.models import GroupTag, GroupTagShip
from UserRequest.models import UserRequest
from UserRequest.views import addJoinGroupRequest as addJoinGroupRequest
from UserRequest.views import addFriendVisitGroupRequest as addFriendVisitGroupRequest
from UserRequest.views import REQUESTCODE_JOIN as REQUESTCODE_JOIN
from UserRequest.views import REQUESTCODE_FRIENDGROUP_VISIT as REQUESTCODE_FRIENDGROUP_VISIT
from userscore.models import UserScore
from ReferedPersons.models import ReferredPersons
from userscore.views import createUserGroupScore, removeUserGroupScore
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.http import HttpResponseRedirect,HttpResponse
import json
import BBS.cache as cache
# Create your views here.

seglen = 10
'''
创建组：
默认私有属性，创建者为管理员
'''
def creategroup(req):
    if req.method == 'POST':
        groupname = req.POST['groupname']
        groupname = groupname.strip()
        print "groupname=" + groupname
        zone = req.POST['zone']
        username = req.user.username
        resp = {}
        bexist = checkGroupnameExist(username, groupname)
        if bexist == True:
            resp['status_code'] = -1
            return HttpResponse(json.dumps(resp), content_type="application/json")
        user_db = User.objects.get(username=username)
        #创建组
        group = Group.objects.create(name=groupname+'_'+str(datetime.datetime.now()), gpname=groupname, zone=zone, joinApprove=0, isprivate=True)
        group.admin.add(User.objects.get(username=username)) 
        resp['status_code'] = 0
        resp['groupid'] = group.id
        #创建Permission
        contenttype = ContentType.objects.get_for_model(BBS)
        if contenttype is None:
            print "contenttype BBS is None"
        codename = "view_group_" + str(group.id) + "_bbs"  #'view_group_1_bbs
        name = "view bbs content with id " + str(group.id)
        pem1 = Permission.objects.create(codename=codename, name=name, content_type=contenttype)
        group.permissions.add(pem1)  #为组添加权限
        contenttype = ContentType.objects.get_for_model(Group)
        codename = "manage_group_" + str(group.id)  #manage_group_1
        name = "manage group with id " + str(group.id)
        pem2 = Permission.objects.create(codename=codename, name=name, content_type=contenttype)

        user_db.user_permissions.add(pem2)  #为组创建人添加权限
        addUsertoGroup(user_db, group) #把组创建人添加到组
        str_groupid = str(group.id)
        #cache.bbsCache.initCache(str_groupid) #创建cache
        return HttpResponse(json.dumps(resp), content_type="application/json")

'''
checkGroupnameExist
如果名称为adminname的用户作为组管理员角色所在的组里面，有与groupname同名返回True
'''
def checkGroupnameExist(adminname, groupname):
    admin_user = User.objects.get(username=adminname)
    groups_id = [g['id'] for g in admin_user.groups.all().values('id')]
    for gid in groups_id:
        group_db = Group.objects.get(id=gid)
        print "my group:" + group_db.gpname
        if group_db.gpname == groupname:
            if isUserGroupAdmin(adminname, group_db.id):
                print "Admin group duplicated:" + group_db.gpname
                return True
            else:
                print "non-Admin group duplicated."
    return False

def getUserGroupScore_silence(username, groupid):
    try:
        user = User.objects.get(username=username)
        group = Group.objects.get(id=groupid)
        return UserScore.objects.get(user=user, group=group).score
    except Exception:
        print "Exception!!!   Group.getUserGroupScore_silence"
        return 0
    
def inviteuser(req):
    if req.method == 'POST':
        groupid = int(req.POST['groupid'])
        username = req.POST['username']
        requsername = req.user.username
        #check current user has previlege to add user to the group
        requser = User.objects.filter(username=requsername).get()
        usergroups = [group['id'] for group in requser.groups.values('id')]
        if not groupid in usergroups:
            resp = {}
            resp['status_code'] = -1
            resp['msg'] = 'the request userself is not in the group.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        user = User.objects.filter(username=username).get()
        group_db = Group.objects.get(id=groupid)
        print username
        print [group['id'] for group in user.groups.values('id')]
        if groupid in [group['id'] for group in user.groups.values('id')]:
            resp = {}
            resp['status_code'] = 0
            resp['msg'] = 'the user had been in the group.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        addUsertoGroup(user, group_db)
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = 'add user to group successfully.'
        return HttpResponse(json.dumps(resp), content_type="application/json")

'''
isuseradmin
查询请求用户是否是某个组的管理员
'''
def isuseradmin(req):
    if req.method == 'GET' and req.user.is_authenticated():
        groupid = int(req.GET['groupid'])
        username = req.user.username
        resp = {}
        resp['status_code'] = 0
        resp['isadmin'] = isUserGroupAdmin(username, groupid)
        return HttpResponse(json.dumps(resp), content_type="application/json")  

'''
isusermember
查询请求用户是否是某个组的成员
'''
def isusermember(req):
    if req.method == 'GET' and req.user.is_authenticated():
        groupid = int(req.GET['groupid'])
        username = req.user.username
        resp = {}
        resp['status_code'] = 0
        resp['ismember'] = isUserGroupMember(username, groupid)
        return HttpResponse(json.dumps(resp), content_type="application/json")  

'''
isgroupvisitable
查询请求用户是否有权限访问组信息
'''
def isgroupvisitable(req):
    if req.method == 'GET' and req.user.is_authenticated():
        groupid = int(req.GET['groupid'])
        username = req.user.username
        resp = {}
        resp['status_code'] = 0
        resp['isVisitable'] = isGroupVisitable(username, groupid)
        return HttpResponse(json.dumps(resp), content_type="application/json")  


'''
isuserpostful
查询请求用户是否有某个组的发帖权限
用户在组内即有权限发帖
'''
def isuserpostful(req):
    print "req.user=" + req.user.username
    print req.user.is_authenticated()
    if req.method == 'GET' and req.user.is_authenticated():
        groupid = int(req.GET['groupid'])
        username = req.user.username
        resp = {}
        resp['status_code'] = 0
        resp['isPostful'] = isUserPostful(username, groupid)
        return HttpResponse(json.dumps(resp), content_type="application/json")  

def isUserPostful(username, groupid):
    return isUserGroupMember(username, groupid)

def isUserGroupAdmin(username, groupid):
    userid = User.objects.get(username=username).id
    admins = getGroupAdmins(groupid)
    adminids = [admin['id'] for admin in admins]
    if userid in adminids:
        return True
    else:
        return False

def isUserGroupMember(username, groupid):
    print "isUserGroupMember"
    try:
        user = User.objects.get(username=username)
        groups_queries = user.groups.all().values()
    except Exception, e:
        print e
        return False
    print Group.objects.get(id=groupid).gpname
    usergroupids = [group['id'] for group in groups_queries]
    print usergroupids
    if groupid in usergroupids:
        print str(groupid)+"True"
        return True
    else:
        print str(groupid)+"False"
        return False

def isGroupVisitable(username, groupid):
    if isUserGroupMember(username, groupid):
        return True
    try:
        '''查询可以浏览的私有组'''
        mygroups = User.objects.get(username=username).groups.values('id')
        mygroupids = [group['id'] for group in mygroups]
        groupids = []
        for mygroupid in mygroupids:
            privategroups = PrivateGroupConfig.objects.filter(groupid=groupid, viewableTo=mygroupid).values()
            if len(privategroups) > 0: 
                return True
        return False
    except Exception:
        return False
'''
isUserAbleBrowseGroup
判断用户是否有查看组内话题的权限
'''
def isUserAbleBrowseGroup(username, groupid):
    print "isUserAbleBrowseGroup"
    '''用户有访问自己所在组的权限'''
    if isUserGroupMember(username, groupid):
        return True
    try:
        '''有浏览公开组的权限'''
        isprivate = Group.objects.get(id=groupid).isprivate
        if isprivate == False:
            return True
        '''对于设置了适合友邻的私有组，有浏览权限'''
        friendgroups = __getFriendGroups(groupid)
        friendgroupids = [group['viewableTo'] for group in friendgroups]
        mygroups = User.objects.get(username=username).groups.values('id')
        mygroupids = [group['id'] for group in mygroups]
        print mygroupids
        print friendgroupids
        for id in mygroupids:
            if id in friendgroupids:
                return True
        return False
    except Exception, e:
        print e
        return False

'''
__getFriendGroups
返回指定组的友邻组列表
'''
def __getFriendGroups(groupid):
    return PrivateGroupConfig.objects.filter(groupid=groupid).values()
'''
attachtag
组管理员给组添加系统已存在的组标签
'''
def attachtag(req):
    if req.method == 'POST':
        print req.POST
        tagname = req.POST['tagname']
        groupid = int(req.POST['groupid'])
        resp = {}
        isgroupAdmin = isUserGroupAdmin(req.user.username, groupid)
        if isgroupAdmin == False:
                resp['status_code'] = -1
                resp['msg'] = 'non admin user is forbidden to attach tag.'
                return HttpResponse(json.dumps(resp), content_type="application/json")

        '''检查该group是否已经设置了tagname'''
        try:
            group_db = Group.objects.get(id=groupid)
            grouptags = GroupTagShip.objects.filter(group=group_db).all().values('grouptag')
            for tag in grouptags:
                if GroupTag.objects.get(id=tag['grouptag']).tagname == tagname:
                    resp['status_code'] = 0
                    resp['msg'] = 'skip add, because the group has already set this tag.'
                    return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
            print e
            resp['status_code'] = -1
            resp['msg'] = 'failed.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        try:
            grouptag = GroupTag.objects.get(tagname=tagname)
        except Exception,e:
            #系统没有该组标签
            print e
            resp['status_code'] = -1
            resp['msg'] = 'server system does not has this tag.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        '''添加tag'''
        group_db = Group.objects.get(id=groupid)
        tag_db = GroupTag.objects.get(tagname=tagname)
        GroupTagShip.objects.create(group=group_db, grouptag=tag_db)
        resp['status_code'] = 0
        resp['msg'] = 'add tag for group successfully.'
        return HttpResponse(json.dumps(resp), content_type="application/json")

'''
detachtag
组管理员给组移除组标签
'''
def detachtag(req):
    if req.method == 'POST':
        tagname = req.POST['tagname']
        groupid = int(req.POST['groupid'])
        resp = {}
        isgroupAdmin = isUserGroupAdmin(req.user.username, groupid)
        if isgroupAdmin == False:
                resp['status_code'] = -1
                resp['msg'] = 'non admin user is forbidden to detach tag.'
                return HttpResponse(json.dumps(resp), content_type="application/json")
        try:
            grouptag = GroupTag.objects.get(tagname=tagname)
            group = Group.objects.get(id=groupid)
        except Exception:
            resp['status_code'] = -1
            resp['msg'] = 'failed. the system does not have the tag, or the group does not exist.'
            return HttpResponse(json.dumps(resp), content_type="application/json")   

        grouptag = GroupTag.objects.get(tagname=tagname)
        group = Group.objects.get(id=groupid)
        grouptagship = GroupTagShip.objects.filter(group=group, grouptag=grouptag)
        if len(grouptagship) == 1:
            grouptagship = GroupTagShip.objects.filter(group=group, grouptag=grouptag)
            grouptagship.delete()
            resp['status_code'] = 0
            resp['msg'] = 'del tag for group successfully.'
            return HttpResponse(json.dumps(resp), content_type="application/json")      
        elif len(grouptagship) == 0:
            resp['status_code'] = 0
            resp['msg'] = 'skip, because the group does not has this tag.'
            return HttpResponse(json.dumps(resp), content_type="application/json")      

def getallservertags(req):
    if req.method == 'GET':
        resp = {}
        tags_queries = GroupTag.objects.all().values('tagname')
        tags = []
        for tag in tags_queries:
            tags.append({'tagname':tag['tagname']})
        resp['status_code'] = 0
        resp['tags'] = tags
        return HttpResponse(json.dumps(resp), content_type="application/json")      

'''
isjoinRequiresApprove
加入组是否需要审核
'''
def isjoinRequiresApprove(groupid):
    group = Group.objects.get(id=groupid)
    return group.isprivate

def addUsertoGroup(user_db, group_db):
    user_db.groups.add(group_db)
    createUserGroupScore(user_db, group_db.id)
def removeUserfromGroup(user_db, group_db):
    user_db.groups.remove(group_db)
    removeUserGroupScore(user_db, group_db.id)
def addFriendVisitFromGroup(visitedgroup, visitgroup, biddirectvisit = False):
    addFriendVisitFromGroup_impl(visitedgroup.id, visitgroup.id)
    if biddirectvisit == True:
        addFriendVisitFromGroup_impl(visitgroup.id, visitedgroup.id)

'''
joingroup
直接加入组
'''
def joingroup(req):
    if req.method == 'POST' and req.user.is_authenticated():
        try:
            username = req.user.username
            groupid = req.POST['groupid']
            resp = {}
            print "1111111111111111"
            group_db = Group.objects.get(id=groupid)
            '''查找请求加入的用户是否已经在组里'''
            users_set = group_db.user_set.all()
            print "2222222222222222"
            #userlist = [user for user in users_set]
            for user_set in users_set:
                user_db = User.objects.get(username=str(user_set))
                print "333333333333333"
                if user_db.username == username:
                    resp['status_code'] = -2
                    resp['msg'] = "Skiped join, because you are already in group"
                    return HttpResponse(json.dumps(resp), content_type="application/json")
            '''检查是否还需要审核'''
            isallowedJoin = False
            if isjoinRequiresApprove(group_db.id) == False:
                isallowedJoin = True
            else:
                joinrequest_db = UserRequest.objects.get(group=group_db)
                isallowedJoin = joinrequest_db.isapproved

            if isallowedJoin == True:
                user_db = User.objects.get(username=username)
                addUsertoGroup(user_db, group_db)
                print "7777777777777"
                group = convertGroupDBtoJson(group_db)
                print "88888888888888"
                resp['status_code'] = 0
                resp['msg'] = "Add user to group successfully"
                resp['data'] = getUserGroupInfo(username, group['id'])
                print "9999999999999999999"
                return HttpResponse(json.dumps(resp), content_type="application/json")
            else:
                resp['status_code'] = -1
                resp['msg'] = "user need approve before join the group"
                return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
            print e
            resp['status_code'] = -1
            resp['msg'] = "Add user to group failed"
            return HttpResponse(json.dumps(resp), content_type="application/json")

def request_join_group(req):
    if req.method == 'POST' and req.user.is_authenticated():
        username = req.user.username
        groupid = req.POST['groupid']
        requesttext = req.POST['requesttext']
        resp = {}
        '''过滤加入公开组的请求'''
        if isjoinRequiresApprove(groupid) == False:
            resp['status_code'] = -1
            resp['msg'] = "The requested group does not require approve to join"
            return HttpResponse(json.dumps(resp), content_type="application/json")
        '''查找请求加入的用户是否已经在组里'''
        group_db = Group.objects.get(id=groupid)
        users_set = group_db.user_set.all()
        print "2222222222222222"
        #userlist = [user for user in users_set]
        for user_set in users_set:
            user_db = User.objects.get(username=str(user_set))
            print "333333333333333"
            if user_db.username == username:
                resp['status_code'] = 1
                resp['msg'] = "Skiped join, because you are already in group"
                return HttpResponse(json.dumps(resp), content_type="application/json")

        try:
                user = User.objects.get(username=username)
                group = Group.objects.get(id=groupid)
                addrequest = addJoinGroupRequest(user, group, requesttext)
                resp['status_code'] = 0
                resp['msg'] = "requested successfully, wait for group admin to approve"
                return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
            resp['status_code'] = -1
            resp['msg'] = "failed to store your request in system"
            print e
            return HttpResponse(json.dumps(resp), content_type="application/json")

def request_friendgroupvisit(req):
    if req.method == 'POST' and req.user.is_authenticated():
        groupid = int(req.POST['groupid'])
        fromgroupid = int(req.POST['fromgroupid'])
        targetgroupid = int(req.POST['targetgroupid'])
        #biddirectvisit = bool(req.POST['biddirectvisit'])
        requesttext = req.POST['requesttext']
        resp = {}
        #print groupid
        #print targetgroupid
        #print fromgroupid
        '''安全性检查'''
        isallowed = False
        username = req.user.username
        user = User.objects.get(username=username)
        if groupid == targetgroupid:  #直接向目标组请求，请求方只有组管理员才有权限
            if isUserGroupAdmin(username, fromgroupid):
                isallowed = True
        elif groupid == fromgroupid:    #请求方组内向组管理员请求，请求方组成员有权限
            if isUserGroupMember(username, fromgroupid):
                isallowed = True
        if isallowed == True:
            print "1111111111"
            try:
                group = Group.objects.get(id=groupid)
                print "2222222222"
                addFriendVisitGroupRequest(user, group, fromgroupid, targetgroupid, requesttext)
                print "33333333333333"
                resp['status_code'] = 0
                resp['msg'] = "request is stored in system successfully"
                return HttpResponse(json.dumps(resp), content_type="application/json")
            except Exception, e:
                resp['status_code'] = -1
                resp['msg'] = "failed to store your request in system"
                print e
                return HttpResponse(json.dumps(resp), content_type="application/json")
        else:
            resp['status_code'] = -2
            resp['msg'] = "you are not allowed to operate"
            return HttpResponse(json.dumps(resp), content_type="application/json")  
    else:
        resp['status_code'] = -3
        resp['msg'] = "check your account and request method"
        return HttpResponse(json.dumps(resp), content_type="application/json")  


def removeuserfromgroup(req):
    if req.method == 'POST':
        requsername = req.user.username
        groupid = int(req.POST['groupid'])
        username = req.POST['username']
        resp = {}
        '''to do req.user.is_authenticated()'''
        if username == requsername:
            resp['status_code'] = -1
            resp['msg'] = "remove other user from group failed, because target user to remove is request user"
            return HttpResponse(json.dumps(resp), content_type="application/json")
        if isUserGroupAdmin(requsername, groupid):
            user = User.objects.get(username=username)
            group = Group.objects.get(id=groupid)
            removeUserfromGroup(user, group)
            resp['status_code'] = 0
            resp['msg'] = 'remove other user from group successfully'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        else:
            resp['status_code'] = -1
            resp['msg'] = "remove other user from group failed, because only group admin is able to remove user"
            return HttpResponse(json.dumps(resp), content_type="application/json")

def exitgroup(req):
    if req.method == 'POST' and req.user.is_authenticated():
        requsername = req.user.username
        groupid = int(req.POST['groupid'])
        resp = {}
        if isUserGroupMember(requsername, groupid):
            try:
                user = User.objects.get(username=requsername)
                group = Group.objects.get(id=groupid)
                removeUserfromGroup(user, group)
                resp['status_code'] = 0
                resp['msg'] = 'exit group successfully'
                return HttpResponse(json.dumps(resp), content_type="application/json")
            except Exception, e:
                print e
                raise e
                #resp['status_code'] = -1
                #resp['msg'] = 'exit group failed'
                #return HttpResponse(json.dumps(resp), content_type="application/json")

def searchgroup(req):
    if req.method == 'GET':
        name = req.GET['name']
        groups = Group.objects.filter(name__icontains=name).values('id','gpname','isprivate')
        grouplist = [x for x in groups]
        #grouplist = [{"id":1,"gpname":"xxx", "isprivate":1}]
        print len(grouplist)
        datalist = []
        for group in grouplist:
            group_db = Group.objects.get(id=group['id'])
            users_set = group_db.user_set.all()
            memberNbr = len(users_set)
            datalist.append({
                "groupid":group['id'],
                "groupname":group['gpname'],
                "memberNbr":memberNbr,
                "admin":getGroupAdmins(group['id'])[0]['username'],
                "ismember":isUserGroupMember(req.user.username, group['id']),
                "isprivate":group['isprivate'],
                "isbrowsable":isUserAbleBrowseGroup(req.user.username, group['id'])
            })
        resp = {}
        resp['status_code'] = 0
        resp['data'] = datalist
        return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
getGroupAdmins
返回[{'id':userid, 'username':username}]
'''
def getGroupAdmins(groupid):
            group_db = Group.objects.get(id=groupid)
            admins = group_db.admin.all().values('id', 'username')
            return admins

def searchgroupoffriend(req):
    if req.method == 'GET':
        name = req.GET['name']
        groups = Group.objects.filter(name__icontains=name).values('id','gpname','isprivate')
        grouplist = [x for x in groups]
        #grouplist = [{"id":1,"gpname":"xxx", "isprivate":1}]
        print len(grouplist)
        datalist = []
        for group in grouplist:
            group_db = Group.objects.get(id=group['id'])
            users_set = group_db.user_set.all()
            memberNbr = len(users_set)
            admin = getGroupAdmins(group_db.id)[0]['username']
            datalist.append({
                "groupid":group['id'],
                "groupname":group['gpname'],
                "memberNbr":memberNbr,
                "admin":admin,
                "isprivate":group['isprivate']
            })
        resp = {}
        resp['status_code'] = 0
        resp['data'] = datalist
        return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
searchviewablegroup
根据名称搜索公开组，设置友邻的私有组
'''
def searchviewablegroup(req):
    if req.method == 'GET':
        name = req.GET['name']
        datalist = []
        username = req.user.username
        '''查询可以浏览的私有组'''

        mygroups = User.objects.get(username=username).groups.values('id')
        mygroupids = [group['id'] for group in mygroups]
        for groupid in mygroupids:
            privategroups = PrivateGroupConfig.objects.filter(viewableTo=groupid).values()
            for group in privategroups:
                if group['groupid'] not in groupids:
                    groupids.append(group['groupid'])
                    groups.append(getUserGroupInfo(username, group['groupid']))
                    group_db = Group.objects.get(id=group['groupid'])
                    memberNbr = len(group_db.user_set.all())
                    datalist.append( {
                            "groupid":group_db.id,
                            "groupname":group_db.gpname,
                            "memberNbr":memberNbr,
                            "admin":getGroupAdmins(group_db.id)[0]['username'],
                            "ismember":isUserGroupMember(username, group_db.id),
                            "isprivate":group_db.isprivate
                        })
        
        '''查询共有组'''
        groups = Group.objects.filter(isprivate=False).filter(name__icontains=name).values('id','gpname','isprivate')
        for group in groups:
            memberNbr = len(Group.objects.get(id=group['id']).user_set.all())
            datalist.append({
                "groupid":group['id'],
                "groupname":group['gpname'],
                "memberNbr":memberNbr,
                "admin":getGroupAdmins(group['id'])[0]['username'],
                "ismember":isUserGroupMember(req.user.username, group['id']),
                "isprivate":group['isprivate'],
                "isbrowsable":isUserAbleBrowseGroup(req.user.username, group['id'])
            })


        resp = {}
        resp['status_code'] = 0
        resp['data'] = datalist
        return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
searchpublicgroupbyname
根据名称搜索所以的公开组
'''
def searchpublicgroupbyname(req):
    if req.method == 'GET':
        name = req.GET['name']
        datalist = []
        '''查询共有组'''
        groups = Group.objects.filter(isprivate=False).filter(name__icontains=name).values('id','gpname','isprivate')
        for group in groups:
            memberNbr = len(Group.objects.get(id=group['id']).user_set.all())
            datalist.append({
                "groupid":group['id'],
                "groupname":group['gpname'],
                "memberNbr":memberNbr,
                "admin":getGroupAdmins(group['id'])[0]['username'],
                "ismember":isUserGroupMember(req.user.username, group['id']),
                "isprivate":group['isprivate'],
                "isbrowsable":isUserAbleBrowseGroup(req.user.username, group['id'])
            })
        resp = {}
        resp['status_code'] = 0
        resp['data'] = datalist
        return HttpResponse(json.dumps(resp), content_type="application/json")

'''
searchallgroupbyname
根据名称搜索所有的组，公开组，私有组
'''
def searchallgroupbyname(req, nseg):
    if req.method == 'GET':
        name = req.GET['name'] 
        username = ""
        if req.user.is_authenticated():
            username = req.user.username
        datalist = []
        resp = {}
        try:
            status_code, datalist = getTribesbygroupName(name=name, nseg=int(nseg), username=username)
        except NoMoreDBtoRead:
            resp['status_code'] = -1
            resp['error_code'] = 2
            resp['data'] = []
            resp['nseg'] = int(nseg)
            return HttpResponse(json.dumps(resp), content_type="application/json")

        resp['status_code'] = status_code
        resp['data'] = datalist
        resp['nseg'] = int(nseg)
        return HttpResponse(json.dumps(resp), content_type="application/json")

'''
getTribesbygroupName
return status_code, datalist
'''
def getTribesbygroupName(name, nseg, username):
    assert(nseg > 0)
    groups = Group.objects.filter(name__icontains=name).values()[(nseg-1)*seglen: nseg*seglen]
    if len(groups) == 0:
        raise NoMoreDBtoRead
    else:
        datalist = []
        for group in groups:
            memberNbr = len(Group.objects.get(id=group['id']).user_set.all())
            datalist.append({
                "groupid":group['id'],
                "groupname":group['gpname'],
                "memberNbr":memberNbr,
                "admin":getGroupAdmins(group['id'])[0]['username'],
                "ismember":isUserGroupMember(username, group['id']),
                "isprivate":group['isprivate'],
                "isbrowsable":isUserAbleBrowseGroup(username, group['id'])
            })
        return 0, datalist

def getTribebyname(name, username):
    groups = Group.objects.filter(name=name).values()
    if len(groups) == 0:
        raise NoMoreDBtoRead
    else:
        datalist = []
        for group in groups:
            memberNbr = len(Group.objects.get(id=group['id']).user_set.all())
            datalist.append({
                "groupid":group['id'],
                "groupname":group['gpname'],
                "memberNbr":memberNbr,
                "admin":getGroupAdmins(group['id'])[0]['username'],
                "ismember":isUserGroupMember(username, group['id']),
                "isprivate":group['isprivate'],
                "isbrowsable":isUserAbleBrowseGroup(username, group['id'])
            })
        return 0, datalist

def getTribebyid(groupid, username):
    group = Group.objects.filter(id=groupid).values()[0]
    if len(group) == 0:
        raise NoMoreDBtoRead
    else:
        memberNbr = len(Group.objects.get(id=group['id']).user_set.all())
        return {
                "groupid":group['id'],
                "groupname":group['gpname'],
                "memberNbr":memberNbr,
                "admin":getGroupAdmins(group['id'])[0]['username'],
                "ismember":isUserGroupMember(username, group['id']),
                "isprivate":group['isprivate'],
                "isbrowsable":isUserAbleBrowseGroup(username, group['id'])
        }
'''
searchallgroupbytag
根据组标签搜索所有的组，公开组，私有组
'''
def searchallgroupbytag(req, nseg):
    if req.method == 'GET':
        name = req.GET['tagname']
        print name
        username = ""
        if req.user.is_authenticated():
            username = req.user.username
        resp = {}
        try:
            status_code, datalist = getGroupsbygroupTag(grouptag=name, nseg=int(nseg), username=username)
        except NoMoreDBtoRead:
            resp['status_code'] = -1
            resp['error_code'] = 2
            resp['nseg'] = int(nseg)
            return HttpResponse(json.dumps(resp), content_type="application/json")

        resp['status_code'] = status_code
        resp['data'] = datalist
        resp['nseg'] = int(nseg)
        return HttpResponse(json.dumps(resp), content_type="application/json")

class NoMoreDBtoRead(Exception):
    pass
'''
getGroupsbygroupTag
return status_code, datalist
'''
def getGroupsbygroupTag(grouptag, nseg, username):
    assert(nseg > 0)
    try:
        grouptag_db = GroupTag.objects.get(tagname=grouptag)
        grouptagships = GroupTagShip.objects.filter(grouptag=grouptag_db).values()[(nseg-1)*seglen: nseg*seglen]
        if len(grouptagships) == 0:
            raise NoMoreDBtoRead
        else:
            datalist = []
            for ship in grouptagships:
                print "ship"
                print ship['group_id']
                group = Group.objects.filter(id=ship['group_id']).values()[0]
                print group
                print group['id']
                print group['gpname']
                memberNbr = len(Group.objects.get(id=group['id']).user_set.all())

                datalist.append({
                    "groupid":group['id'],
                    "groupname":group['gpname'],
                    "memberNbr":memberNbr,
                    "admin":getGroupAdmins(group['id'])[0]['username'],
                    "ismember":isUserGroupMember(username, group['id']),
                    "isprivate":group['isprivate'],
                    "isbrowsable":isUserAbleBrowseGroup(username, group['id'])
                })
            print datalist
            return 1, datalist
    except Exception, e:
        print e
        raise NoMoreDBtoRead
'''
addFriendVisitFromGroup_impl
在groupid的友邻列表里添加friendgroupid，以使friendgroupid组能访问groupid组
'''
def addFriendVisitFromGroup_impl(groupid, friendgroupid):
        friendgroups_queries = PrivateGroupConfig.objects.filter(groupid=groupid).values()
        '''检查数据库中如果已经存在该友邻记录则不更改数据库'''
        for friendgroup in friendgroups_queries:
            if friendgroup['viewableTo'] == friendgroupid:
                return
        '''添加友邻记录'''
        PrivateGroupConfig.objects.create(groupid=groupid, viewableTo=friendgroupid)

'''
add_friendvisitfrom_group
建议复用函数addFriendVisitFromGroup
'''
def add_friendvisitfrom_group(req):
    if req.method == 'POST':
        groupid = req.POST['groupid']
        friendgroupid = req.POST['friendgroupid']
        resp = {}
        friendgroups_queries = PrivateGroupConfig.objects.filter(groupid=groupid).values()
        '''重复性检查'''
        for friendgroup in friendgroups_queries:
            if friendgroup['viewableTo'] == friendgroupid:
                resp['status_code'] = 0
                resp['msg'] = "skipped, because the friend group already was set"
                return HttpResponse(json.dumps(resp), content_type="application/json")
        '''添加友邻记录'''
        newfriendgroupid = PrivateGroupConfig.objects.create(groupid=groupid, viewableTo=friendgroupid)
        if newfriendgroupid > 0:
            resp['status_code'] = 0
            resp['msg'] = "added friend group successfully"
            return HttpResponse(json.dumps(resp), content_type="application/json")
        else:
            resp['status_code'] = -1
            resp['msg'] = "added friend group failed"
            return HttpResponse(json.dumps(resp), content_type="application/json")

def del_friendvisitfrom_group(req):
    if req.method == 'POST':
        groupid = req.POST['groupid']
        friendfromgroupid = req.POST['friendfromgroupid']
        resp = {}
        PrivateGroupConfig.objects.filter(groupid=groupid, viewableTo=friendfromgroupid).delete()
        resp['status_code'] = 0
        resp['msg'] = "delete friend group successfully"
        return HttpResponse(json.dumps(resp), content_type="application/json")

def switchprivatepublic(req):
    if req.method == 'POST':
        isprivate_lowcase = req.POST['isprivate'].lower()
        if isprivate_lowcase == "true":
            isprivate = True
        elif isprivate_lowcase == "false":
            isprivate = False
        else:
            resp['status_code'] = -1
            resp['msg'] = "unknown parameter:isprivate"
            return HttpResponse(json.dumps(resp), content_type="application/json")   
        groupid = req.POST['groupid']
        resp = {}
        group = Group.objects.get(id=groupid)
        group.isprivate = isprivate
        group.save()
        resp['status_code'] = 0
        resp['msg'] = "switch successfully"
        return HttpResponse(json.dumps(resp), content_type="application/json")        

def getgroupconfig(req):
    if req.method == 'GET':
        groupid = int(req.GET['groupid'])
        '''isprivate'''
        isprivate = Group.objects.filter(id=groupid).get().isprivate
        '''groupTag'''
        groupTags = []
        group = Group.objects.get(id=groupid)
        groupTag_json = GroupTagShip.objects.filter(group=group).values('grouptag')
        for tag in groupTag_json:
            groupTags.append({
                'tagname':GroupTag.objects.get(id=tag['grouptag']).tagname
            })
        print "groupTags="
        print groupTags
        '''获取能访问groupid组的友邻发起组friendvisitfromGroups'''
        friendvisitfromGroups = []
        resp = {}
        if isprivate == True or isprivate == False:
            friendVisitFromGroups_db = PrivateGroupConfig.objects.filter(groupid=groupid)
            if len(friendVisitFromGroups_db) > 0:
                for friendVisitFromGroup_db in friendVisitFromGroups_db.values('viewableTo'):
                    friendvisitfromgroup = {}
                    friendvisitfromgid = friendVisitFromGroup_db['viewableTo']
                    friendvisitfromgroup['groupid'] = friendvisitfromgid
                    group_db = Group.objects.get(id=friendvisitfromgid)
                    friendvisitfromgroup['groupname'] = group_db.gpname
                    friendvisitfromgroup['admin'] = getGroupAdmins(group_db.id)[0]['username']
                    friendvisitfromGroups.append(friendvisitfromgroup)
            resp['status_code'] = 0
            resp['groupid'] = groupid
            resp['isprivate'] = isprivate
            resp['friendvisitfromgroups'] = friendvisitfromGroups
            resp['groupTags'] = groupTags
            return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
getAllgroups
  get groups id and groupname
'''
def getAllgroups(req):
    if req.method == 'GET':
        groups = []
        groups_db = Group.objects.all()
        for group in groups_db:
            groupinfo = {}
            groupinfo['groupid'] = group.id
            groupinfo['groupname'] = group.gpname
            groups.append(groupinfo)
        resp = {}
        resp['info'] = groups
        resp['status_code'] = 0
        resp['msg'] = 'get all groups name successfully.'
        return HttpResponse(json.dumps(resp), content_type="application/json")        

'''
getUsergroups
  get groups id and groupname
'''
def getUsergroups(req):
    #print req.session.keys()
    #print req.user.username
    #print req.META
    groups = []
    if req.method == 'GET':
        if req.user.is_authenticated() == False:
            print "user is unauthorized"
            resp = {}
            resp['joinedgroups'] = []
            resp['viewablegroups'] = []
            resp['status_code'] = 0
            resp['msg'] = 'get AnonymousUser groups successfully.'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        else:    
            username = req.user.username
            resp = {}
            #print req.user.username
            if len(User.objects.filter(username=username)) == 0:#用户不存在
                resp = {}
                resp['info'] = groups
                resp['status_code'] = 0
                raise Exception
                #resp['msg'] = 'get all groups name successfully.'
                #return HttpResponse(json.dumps(resp), content_type="application/json")
            for group in User.objects.get(username=username).groups.values():
                #print group['gpname']
                groupinfo = getUserGroupInfo(username, group['id'])
                groups.append(groupinfo)
            resp['joinedgroups'] = groups
            joinedgroupids = [group['groupid'] for group in groups]
            friendviewablegroups = []
            friendvisitgroupsvisitedfrom = []
            groupids = [] #用于重复性检查
            '''查询可以浏览的私有组，不包括已加入的组。含重复性检查'''
            mygroups = User.objects.get(username=req.user.username).groups.values('id')
            mygroupids = [group['id'] for group in mygroups]
            for mygroupid in mygroupids:
                privategroups = PrivateGroupConfig.objects.filter(viewableTo=mygroupid).values()
                for group in privategroups:
                    if group['groupid'] in joinedgroupids:  #已加入的组不重复统计
                        continue

                    if group['groupid'] not in groupids:   #当用户的多个组，都被设置为某个组的友邻组，不重复统计这个组
                        groupids.append(group['groupid'])  # 不重复的友邻组添加进groupids
                        friendviewablegroups.append(getUserGroupInfo(username, group['groupid']))
                        #只添加这个组一次记录
                        friendvisitgroupsvisitedfrom.append({
                                'groupid':group['groupid'],
                                'visitedfromgids':[mygroupid]
                            })
                    else:                      
                    # 当先前遍历用户所在的组，已经设置为group这个组的友邻组，添加用户所在的组，不重复添加这个组
                        for friendvisitgroup in friendvisitgroupsvisitedfrom:
                            if friendvisitgroup['groupid'] == group['groupid']:
                                friendvisitgroup['visitedfromgids'].append(mygroupid)

            resp['friendviewablegroups'] = friendviewablegroups
            resp['friendvisitgroupsvisitedfrom'] = friendvisitgroupsvisitedfrom
            resp['status_code'] = 0
            resp['msg'] = 'get all groups name successfully.'
            return HttpResponse(json.dumps(resp), content_type="application/json")


def convertGroupDBtoJson(group_db):
    group = {}
    group['id'] = group_db.id
    group['gpname'] = group_db.gpname
    group['zone'] = group_db.zone
    group['joinApprove'] = group_db.joinApprove
    group['isprivate'] = group_db.isprivate
    return group

'''
getUserGroupInfo
 返回UserGroupInfo数据结构
 输入groupid
'''
def getUserGroupInfo(username, groupid):
    group = Group.objects.get(id=groupid)
    groupinfo = {}
    groupinfo['groupid'] = group.id
    groupinfo['groupname'] = group.gpname
    groupinfo['admin'] = group.admin.all()[0].username
    postful = isUserPostful(username, group.id)
    groupinfo['isPostful'] = postful
    groupinfo['isFavorite'] = False;
    isjoined = isUserGroupMember(username, group.id)
    groupinfo['isJoined'] = isjoined
    isadmin = isUserGroupAdmin(username, group.id)
    groupinfo['isAdmin'] = isadmin
    return groupinfo


def getGroupUsers(req, groupid):
    if req.method == 'GET':
        group = Group.objects.get(id=groupid)
        users = []
        users_set = group.user_set.all()#.values('id','username','nickname')
        for user_set in users_set:
            print user_set
            user_db = User.objects.get(username=str(user_set))
            user = {}
            user['id'] = user_db.id
            user['username'] = user_db.username
            user['nickname'] = user_db.nickname
            user['isadmin'] = isUserGroupAdmin(user_db.username, groupid)
            users.append(user)
       
        resp = {}
        resp['status_code'] = 0
        resp['data'] = users
        return HttpResponse(json.dumps(resp), content_type="application/json") 


'''
getUnhandledRequests
返回用户申请加入指定组的所有没有处理的请求记录
如果是用户加入组的请求，fromgroupid=None, fromgroupname=""
'''
def getUnhandledRequests(req):
    if req.method == 'GET' and req.user.is_authenticated():
        groupid = int(req.GET['groupid'])
        group = Group.objects.get(id=groupid)
        '''请求用户必须能访问该组'''
        requsername = req.user.username
        isallowed = False
        if isUserAbleBrowseGroup(requsername, groupid):
            isallowed = True
        if isallowed == True:
            unhandled_requests = group.userrequest_set.all().filter(isapproved=None).values()
            requests = []
            for request in unhandled_requests:
                username = User.objects.get(id=request['fromuserid']).username
                fromgroupid = request['fromgroupid']
                fromgroupname = ""
                if fromgroupid is not None:
                    fromgroupname = Group.objects.get(id=fromgroupid).gpname
                title = ""
                targetgroupname = ""
                if request['requestcode'] == REQUESTCODE_FRIENDGROUP_VISIT:
                    targetgroupname = Group.objects.get(id=request['targetgroupid']).gpname
                    if groupid == request['targetgroupid']:
                        title = username + "申请" + fromgroupname + "访问" + targetgroupname
                    elif groupid == fromgroupid:
                        title = username + "想要本组访问" + targetgroupname
                elif request['requestcode'] == REQUESTCODE_JOIN:
                    title = username + "申请加入"
                requests.append(
                    {
                        "requestcode":request['requestcode'],
                        "groupid":groupid,
                        "fromgroupid":fromgroupid,
                        "targetgroupid":request['targetgroupid'],
                        "targetgroupname":targetgroupname,
                        "fromgroupname":fromgroupname,
                        "fromuser":username,
                        #"biddirectvisit":request['fromuserallowvisited'],
                        "title": title,
                        "requesttext":request['requesttext'],
                        "requestdatetime":str(request['requestdatetime'])
                    }
                )
            resp = {}
            resp['status_code'] = 0
            resp['requests'] = requests

            return HttpResponse(json.dumps(resp), content_type="application/json") 
        print "eeeeeeeeee"
'''
approvejoin
管理员批准用户加入组
将UserRequest的记录的isapproved字段置为True，将用户添加到组
'''
def approvejoin(req):
    if req.method == 'POST' and req.user.is_authenticated():
        requsername = req.user.username
        username = req.POST['username']
        groupid = int(req.POST['groupid'])
        '''请求用户必须是组管理员'''
        if isUserGroupAdmin(requsername, groupid):
            resp = {}
            try:
                user = User.objects.get(username=username)
                group = Group.objects.get(id=groupid)
                userrequest = UserRequest.objects.get(group=group, fromuserid=user.id, requestcode=REQUESTCODE_JOIN, isapproved=None)
                userrequest.isapproved = True
                userrequest.save()
                addUsertoGroup(user, group)
                resp['status_code'] = 0
                resp['msg'] = "request is approved, user is added to the group"
                return HttpResponse(json.dumps(resp), content_type="application/json") 
            except Exception, e:
                resp['status_code'] = -1
                resp['msg'] = "Operation failed"
                print e
                return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
refusejoin
管理员拒绝用户加入组的申请
将UserRequest的记录的isapproved字段置为False
'''
def refusejoin(req):
    if req.method == 'POST' and req.user.is_authenticated():
        requsername = req.user.username
        username = req.POST['username']
        groupid = int(req.POST['groupid'])
        '''请求用户必须是组管理员'''
        if isUserGroupAdmin(requsername, groupid):
            resp = {}
            try:
                user = User.objects.get(username=username)
                group = Group.objects.get(id=groupid)
                userrequest = UserRequest.objects.get(group=group, fromuserid=user.id, requestcode=REQUESTCODE_JOIN, isapproved=None)
                userrequest.isapproved = False
                userrequest.save()
                resp['status_code'] = 0
                resp['msg'] = "request is refused"
                return HttpResponse(json.dumps(resp), content_type="application/json") 
            except Exception, e:
                resp['status_code'] = -1
                resp['msg'] = "Operation failed"
                print e
                return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
refusefriendgroupvisit
管理员拒绝用户友邻访问的申请
将UserRequest的记录的isapproved字段置为False
'''
def refusefriendgroupvisit(req):
    if req.method == 'POST' and req.user.is_authenticated():
        username = req.user.username
        groupid = int(req.POST['groupid'])
        targetgroupid = int(req.POST['targetgroupid'])
        fromgroupid = int(req.POST['fromgroupid'])
        fromuser = req.POST['fromuser']
        #biddirectvisit = bool(req.POST['biddirectvisit'])
        '''请求用户必须是组管理员'''
        if isUserGroupAdmin(username, groupid):
            resp = {}
            try:
                user = User.objects.get(username=username)
                fromuser = User.objects.get(username=fromuser)
                group = Group.objects.get(id=groupid)
                userrequest = UserRequest.objects.get(requestcode=REQUESTCODE_FRIENDGROUP_VISIT, group=group, fromuserid=fromuser.id, 
                                        fromgroupid=fromgroupid, targetgroupid=targetgroupid, isapproved=None)
                userrequest.isapproved = False
                userrequest.save()
                resp['status_code'] = 0
                resp['msg'] = "request is refused"
                return HttpResponse(json.dumps(resp), content_type="application/json") 
            except Exception, e:
                resp['status_code'] = -1
                resp['msg'] = "Operation failed"
                print e
                return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
approvefriendgroupvisit
管理员同意用户友邻访问的申请，如果是组内成员申请访问其他组的申请，只zhuanf和其他组管理员申请访问本组的申请
将UserRequest的记录的isapproved字段置为False
'''
def approvefriendgroupvisit(req):
    if req.method == 'POST' and req.user.is_authenticated():
        username = req.user.username
        groupid = int(req.POST['groupid'])
        targetgroupid = int(req.POST['targetgroupid'])
        fromgroupid = int(req.POST['fromgroupid'])
        fromuser = req.POST['fromuser']
        #把biddirectvisit转换为bool
        #biddirectvisit = bool(req.POST['biddirectvisit']) #当req.POST['biddirectvisit']=false时转换错误
        #print "biddirectvisit=" 
        '''请求用户必须是组管理员'''
        if isUserGroupAdmin(username, groupid):
            resp = {}
            try:
                user = User.objects.get(username=username)
                fromuser = User.objects.get(username=fromuser)
                group = Group.objects.get(id=groupid)
                if groupid == targetgroupid:  #直接向目标组请求
                    userrequest = UserRequest.objects.get(requestcode=REQUESTCODE_FRIENDGROUP_VISIT, group=group, fromuserid=fromuser.id, 
                                        fromgroupid=fromgroupid, targetgroupid=targetgroupid, isapproved=None)
                    userrequest.isapproved = True
                    userrequest.save()
                    targetgroup = Group.objects.get(id=targetgroupid)
                    fromgroup = Group.objects.get(id=fromgroupid)
                    addFriendVisitFromGroup(targetgroup, fromgroup)
                    resp['status_code'] = 0
                    resp['msg'] = "friendgroup is set successfully"
                    return HttpResponse(json.dumps(resp), content_type="application/json") 
                elif fromgroupid == groupid:   #请求方组内向组管理员请求
                    userrequest = UserRequest.objects.get(requestcode=REQUESTCODE_FRIENDGROUP_VISIT, group=group, fromuserid=fromuser.id, 
                                        fromgroupid=fromgroupid, targetgroupid=targetgroupid, isapproved=None)
                    userrequest.isapproved = True
                    userrequest.save()
                    resp['status_code'] = 0
                    resp['msg'] = "the request marked approved"
                    return HttpResponse(json.dumps(resp), content_type="application/json") 
            except Exception, e:
                resp['status_code'] = -1
                resp['msg'] = "Operation failed"
                print e
                return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
getrecommendGroups
根据每个组的点赞量排序公开组
'''
def getrecommendGroups(req, nseg):
    if req.method == 'GET':
        username = req.user.username
        MaxTribes = 10
        topPubGrps_jslist = []
        allPubGrps_jslist = []
        resp = {}
        publicgroups = Group.objects.filter(isprivate=False).values()#[0:MaxTribes]
        for group in publicgroups:
            groupid = group['id']
            gpDianzan = 0
            bbs_set = BBS.objects.filter(groupid=groupid).all()
            for bbs in bbs_set:
                gpDianzan += bbs.dianzancount
            #if gpDianzan > 0:
            print Group.objects.filter(id=groupid).values()[0]['gpname']
            print groupid
            rec = {
                    'tribe':getTribebyid(groupid, username),
                    'dianzan':gpDianzan
            }
            allPubGrps_jslist.append(rec)
        sortdict = {}
        for id in range(len(allPubGrps_jslist)):
            sortdict[str(id)] = allPubGrps_jslist[id]['dianzan']  #以allPubGrps_jslist的下标作为sortdict的key
        sortedlist = sorted(zip(sortdict.values(), sortdict.keys()), reverse=True)  #根据dianzan排序
        print "--------------------------"
        resp['status_code'] = 0
        nrec = 0
        for elem in sortedlist:  # elem is (dianzan, allPubGrps_jslist.id)
            print elem
            id = int(elem[1])
            topPubGrps_jslist.append(allPubGrps_jslist[id]['tribe'])
            nrec += 1
            if nrec >= MaxTribes:
                break
        resp['data'] = topPubGrps_jslist
        print resp['data']
        return HttpResponse(json.dumps(resp), content_type="application/json") 

def getGroupInfo(req):
    if req.method == 'GET':
        username = req.user.username
        groupid = int(req.GET['groupid'])
        print username
        groupname = Group.objects.get(id=groupid).gpname
        datalist = []
        resp = {}
        try:
            status_code, datalist = getTribebyname(name=groupname, username=username)
        except NoMoreDBtoRead:
            resp['status_code'] = -1
            resp['error_code'] = 2
            resp['data'] = []
            #resp['nseg'] = int(nseg)
            return HttpResponse(json.dumps(resp), content_type="application/json")

        resp['status_code'] = status_code
        resp['data'] = datalist
        #resp['nseg'] = int(nseg)
        return HttpResponse(json.dumps(resp), content_type="application/json")

'''
getreferredobjects
{
    'status_code':0,
    'grolist':[
        {
            'groupid':1,
            'rolist':[{
                'roid':1,
                'name':'name'
            }]
        }
    ]
}
'''
def getreferredobjects(req):
    if req.method == 'GET':
        groupstr = req.GET['groups']
        groups = [int(x) for x in groupstr.split('#')]
        grolist = []
        
        for groupid in groups:
            rolist = []
            rodbs = ReferredPersons.objects.filter(groupid=groupid)
            for rodb in rodbs:
                ro = {
                    'roid':rodb.id,
                    'name':rodb.name
                }
                rolist.append(ro)
            gro = {
                'groupid':groupid,
                'rolist':rolist
            }
            grolist.append(gro)
        resp = {}    
        resp['status_code'] = 0
        resp['grolist'] = grolist
        return HttpResponse(json.dumps(resp), content_type="application/json")        
