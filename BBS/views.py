# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os

from django.shortcuts import render
from django import forms
import datetime
import math
from django.utils.timezone import utc
import json
import django.core.serializers
from django.http import HttpResponseRedirect,HttpResponse
from django.contrib.auth.models import Permission
from Users.models import User
from userscore.views import addQuestionScore, AddUserScoreException
from Group.models import Group
from BBS.models import BBS
from django.db.models import Q
import bbs
import cache
import logging  
from Image.models import Image
from Image.views import updateImagePathAndImagedateField

logging.basicConfig(level=logging.DEBUG,  
                    format='%(asctime)s %(filename)s[line:%(lineno)d] %(levelname)s %(message)s',  
                    datefmt='%a, %d %b %Y %H:%M:%S',  
                    filename='test.log',  
                    filemode='w')
# Create your views here.
class PostForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)
    title = forms.CharField(label='标题', max_length=128)
    content = forms.CharField(label='正文')

class PostVoteBBSForm(forms.Form):
    #username = forms.CharField(label='用户名',max_length=100)
    title = forms.CharField(label='标题', max_length=128)
    content = forms.CharField(label='正文', max_length=128)
    vote_options = forms.CharField(label='投票选项', max_length=128)

class PostVoteForm(forms.Form):
    #username = forms.CharField(label='用户名',max_length=100)
    bbsid = forms.IntegerField()
    optionid = forms.IntegerField()
'''
CJsonEncoder is used  to serialize datetime object 
'''
seglen = 10 # bbs count in each segment. Drag down at the page bottom retrieve new segment.
class CJsonEncoder(json.JSONEncoder):  
    def default(self, obj):  
        if isinstance(obj, datetime.datetime):  
            return obj.strftime('%Y-%m-%d %H:%M:%S')  
        elif isinstance(obj, date):  
            return obj.strftime("%Y-%m-%d")  
        else:  
            return json.JSONEncoder.default(self, obj)
			
'''
判断是否是公共组
groupid:int
'''
def isCommonGroup(groupid):
    group = Group.objects.filter(id=groupid).get()
    if group.gpname == "common":
        return True
    else:
        return False

#@login_required       
def postbbs(req):
    if req.method == 'POST':
        print "BBS::postbbs"
        print req.POST
        logging.info("receive postbbs request")
        title = req.POST['title']
        groupid = req.POST['groupid']
        content = req.POST['content']
        imgids = req.POST['imgids']
        imgid_list = []
        if len(imgids) > 0:
            imgidstr_list = imgids.split('#')
            imgid_list = [int(idstr) for idstr in imgidstr_list]
        username = req.user.username
        resp = {}
        '''公共组'''
        '''
        if isCommonGroup(int(groupid)):
            resp['status_code'] = -1
            resp['bbsid'] = -1
            resp['msg'] = 'Forbidden to post in common groups'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        '''
        try:
            bbsid = bbs.postbbs(req)
            '''更新图片记录的bbsid,groupid字段'''
            if bbsid >= 0:
                for imgid in imgid_list:
                    img = Image.objects.get(id=imgid)
                    img.bbsid = bbsid
                    img.groupid = BBS.objects.get(id=bbsid).groupid
                    img.save()
            '''添加关联图片'''
            print "....................."
            print imgid_list
            if bbsid >= 0:
                bbsinstance = BBS.objects.get(id=bbsid)
                print "bbsinstance is retrieved"
                for imgid in imgid_list:
                    bbsinstance.images.add(Image.objects.get(id=imgid))
        except Exception,e:
            resp['status_code'] = -1
            resp['bbsid'] = -1
            resp['msg'] = 'creat post in database fail'
            print "Exception"
            print e
            return HttpResponse(json.dumps(resp), content_type="application/json")
                
        resp['status_code'] = 0
        resp['bbsid'] = bbsid
        resp['msg'] = 'creat post in database success'
        print "bbs:postbbs.resp="
        print resp
        return HttpResponse(json.dumps(resp), content_type="application/json")

def modifystorydate(req):
    if req.method == 'POST':
        bbsid = int(req.POST['id'])
        storydate = req.POST['storydate']  #yyyy-mm-dd hh:mm:ss
        print "storydate=" + storydate
        ampm = 0  #默认没有上下午信息
        '''get POST param ampm'''
        try:
            ampm = int(req.POST['ampm'])
        except Exception, e:
            pass
        resp = {}
        oldstorydate = None
        try:
            userid = User.objects.get(username=req.user.username).id
            bbsdb = BBS.objects.get(id=bbsid)
            imgdate = str(bbs.getdatetime(bbsdb))
            if bbsdb.storydate is not None:
                oldstorydate = str(bbsdb.storydate)
            bbsdb.storydate = storydate #+ '.000000'
            bbsdb.storyampm = ampm
            bbsdb.save()
            imgdate_new = str(bbs.getdatetime(bbsdb)) #bbsdb.storydate
            '''根据storydate更新关联的图片的路径和date字段'''
            '''
            #根据日期判断是否要更新路径
            '''
            bupdate = False
            if imgdate[:7] != imgdate_new[:7]:
                bupdate = True
            for imgdb in bbsdb.images.all():
                if bupdate == True:
                    updateImagePathAndImagedateField(imgdb, imgdate_new, userid)
                else:
                    imgdb.date = imgdate_new
                    imgdb.save()
            resp['status_code'] = 0
            resp['bbsid'] = bbsid
            resp['storydate'] = storydate
            resp['ampm'] = ampm
            resp['msg'] = 'modify storydate success'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
            print e
            resp['status_code'] = -1
            resp['bbsid'] = bbsid
            resp['msg'] = 'modify storydate fail'
            return HttpResponse(json.dumps(resp), content_type="application/json")

def deletestorydate(req):
    if req.method == 'POST':
        bbsid = int(req.POST['id'])
        resp = {}
        try:
            bbsdb = BBS.objects.get(id=bbsid)
            oldstorydate = bbsdb.storydate
            if oldstorydate == None:
                resp['status_code'] = 0
                resp['bbsid'] = bbsid
                resp['msg'] = 'no storydate to delete'
                return HttpResponse(json.dumps(resp), content_type="application/json") 
            imgdate = str(bbs.getdatetime(bbsdb))				
            bbsdb.storydate = None
            bbsdb.storyampm = None
            bbsdb.save()
            imgdate_new = str(bbs.getdatetime(bbsdb)) #bbsdb.createdate
            '''根据createdate更新关联的图片的路径'''
            bupdate = False
            if imgdate[:7] != imgdate_new[:7]:
                bupdate = True
            
            userid = User.objects.get(username=req.user.username).id
            for imgdb in bbsdb.images.all():
                if bupdate == True:
                    updateImagePathAndImagedateField(imgdb, imgdate_new, userid)
                else:
                    imgdb.date = imgdate_new
                    imgdb.save()
            resp['status_code'] = 0
            resp['bbsid'] = bbsid
            resp['msg'] = 'delete storydate success'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
            resp['status_code'] = -1
            resp['bbsid'] = bbsid
            resp['msg'] = 'delete storydate fail'
            return HttpResponse(json.dumps(resp), content_type="application/json")


#@login_required       
def postquestion(req):
    if req.method == 'POST':
        print "BBS::postquestion"
        #print req.POST
        logging.info("receive postquestion request")
        title = req.POST['title']
        groupid = req.POST['groupid']
        content = req.POST['content']
        username = req.user.username
        imgids = req.POST['imgids']
        imgid_list = []
        if len(imgids) > 0:
            imgidstr_list = imgids.split('#')
            imgid_list = [int(idstr) for idstr in imgidstr_list]
        resp = {}
        '''公共组'''
        '''
        if isCommonGroup(int(groupid)):
            resp['status_code'] = -1
            resp['bbsid'] = -1
            resp['msg'] = 'Forbidden to post question in common groups'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        '''
        try:
            bbsid = bbs.postquestion(req)
        except Exception,e:
            resp['status_code'] = -1
            resp['bbsid'] = -1
            resp['msg'] = 'creat post question in database fail'
            print e
            return HttpResponse(json.dumps(resp), content_type="application/json")
        try:
            bbsinstance = BBS.objects.get(id=bbsid)  
            '''更新图片记录的bbsid,groupid,date字段'''
            valid_imgid_list = [imgid for imgid in imgid_list if imgid != -1]
            updateBBSImagesInfo(bbsinstance, valid_imgid_list)
            '''添加关联图片'''
            for imgid in imgid_list:
                bbsinstance.images.add(Image.objects.get(id=imgid))
            resp['status_code'] = 0
            resp['bbsid'] = bbsid
            resp['msg'] = 'creat question post in database success'
            print resp
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception,e:
            resp['status_code'] = 0
            resp['bbsid'] = bbsid
            resp['msg'] = 'fail to add images for bbs'
            print resp
            return HttpResponse(json.dumps(resp), content_type="application/json")

#@login_required       
def closequestion(req):
    print "BBS::closequestion"
    if req.method == 'POST':
        print req.POST
        logging.info("receive closequestion request")
        score = 2#int(req.POST['score'])
        bbsid = int(req.POST['bbsid'])
        answerid = int(req.POST['commentid'])
        whoanswers = req.POST['whoanswers']
        resp = {}
        try:
            bbsinstance = BBS.objects.filter(id=bbsid).get()
            bbsinstance.question_issolved = 1
            bbsinstance.question_answerid = answerid
            bbsinstance.save()
        except Exception:
            resp['status_code'] = -1
            resp['msg'] = 'closed question in database failed'    
            print "e1111111111111111"
            return HttpResponse(json.dumps(resp), content_type="application/json")
        try:
            '''添加解答者关系表信息'''
            resolver = User.objects.filter(username=whoanswers).get()
            bbsinstance.question_resolvedby.add(resolver)
            print "11111111111111111"
            '''添加回答者积分'''
            score = addQuestionScore(whoanswers, bbsid, score)
            resp['status_code'] = 0
            resp['msg'] = 'closed question in database success'
            print resp
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except AddUserScoreException:
            print "e22222222222222222"
            resp['status_code'] = -1
            resp['msg'] = 'Exception happened:AddUserScoreException' 
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception:
            print "e33333333333333333"
            resp['status_code'] = -1
            resp['msg'] = 'Exception happened' 
            return HttpResponse(json.dumps(resp), content_type="application/json")


'''
postvotebbs
   支持投票信息的发帖请求接收处理函数
'''
#@login_required       
def postvotebbs(req):
    print "BBS::postvotebbs"
    if req.method == 'POST':
        print "BBS::postbbs"
        print req.POST
        logging.info("receive postbbs request")
        title = req.POST['title']
        groupid = req.POST['groupid']
        content = req.POST['content']
        imgids = req.POST['imgids']
        imgid_list = []
        if len(imgids) > 0:
            imgidstr_list = imgids.split('#')
            imgid_list = [int(idstr) for idstr in imgidstr_list]
        username = req.user.username
        resp = {}
        '''公共组'''
        '''
        if isCommonGroup(int(groupid)):
            resp['status_code'] = -1
            resp['bbsid'] = -1
            resp['msg'] = 'Forbidden to post in common groups'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        '''
        bbsid = -1
        try:
            bbsid = bbs.postvotebbs(req)
        except Exception,e:
            resp['status_code'] = -1
            resp['bbsid'] = -1
            resp['msg'] = 'creat vote post in database fail'
            print e
            return HttpResponse(json.dumps(resp), content_type="application/json")
        try:
            bbsinstance = BBS.objects.get(id=bbsid)  
            '''更新图片记录的bbsid,groupid,date字段'''
            valid_imgid_list = [imgid for imgid in imgid_list if imgid != -1]
            updateBBSImagesInfo(bbsinstance, valid_imgid_list)
            '''添加关联图片'''
            for imgid in imgid_list:
                bbsinstance.images.add(Image.objects.get(id=imgid))
            resp['status_code'] = 0
            resp['bbsid'] = bbsid
            resp['msg'] = 'creat vote post in database success'
            print resp
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception,e:
            resp['status_code'] = 0
            resp['bbsid'] = bbsid
            resp['msg'] = 'fail to add images for bbs'
            print resp
            return HttpResponse(json.dumps(resp), content_type="application/json")

def updateBBSImagesInfo(bbsinstance, imgid_list):
                '''更新图片记录的bbsid,groupid,date字段'''            
                for imgid in imgid_list:
                    img = Image.objects.get(id=imgid)
                    img.bbsid = bbsinstance.id
                    img.groupid = bbsinstance.groupid
                    img.date = str(bbsinstance.createdate)
                    img.save()

def votebbs(req):
    Method = req.method
    if Method == 'POST':
        print "votebbs"
        body_json = req.POST
        bbsid = int(body_json['bbsid'])
        optionid = int(body_json['optionid'])
        username = body_json['username']
        user_id = User.objects.get(username=username).id
        return bbs.vote(bbsid, optionid, user_id)

def attachimages(req):
    print "attachimages======================="
    Method = req.method
    if Method == 'POST':
        userid = User.objects.get(username=req.user.username).id
        bbsid = int(req.POST['id'])
        imgids = req.POST['imgids'].split('#')
        print imgids
        groupid = BBS.objects.get(id=bbsid).groupid
        '''
        imgs = [{'imgid':imgid, 'path':to_path}]
        '''
        imgs = []
        bupdatevalid = False
        bupdate = False  #是否要更新图片的路径
        try:
            bbsdb = BBS.objects.get(id=bbsid)
            for imgid in [int(x) for x in imgids]:
                print "attach imgid=" + str(imgid)
                imgdb = Image.objects.get(id=imgid)
                imgdb.bbsid = bbsid
                imgdb.groupid = groupid
                '''修改图片的存放路径和date字段与bbsdb的createdate或storydate字段一致'''
                date = str(bbs.getdatetime(bbsdb))
                if bupdatevalid == False:
                    if str(imgdb.date)[:7] != date[:7]:
                        bupdate = True
                        bupdatevalid = True
                    else:
                        bupdate = False
                        bupdatevalid = True
                if bupdatevalid == True and bupdate == True:
                    updateImagePathAndImagedateField(imgdb, date, userid)
                else:
                    imgdb.date = date
                    imgdb.save()
                bbsdb.images.add(imgdb)
                imgs.append({
                    'imgid':imgid,
                    'path':str(imgdb.img) #to_path
                })
            resp = {}
            resp['status_code'] = 0
            resp['imgs'] = imgs
            #resp['msg'] = 'attach images to bbs success'
            return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
            resp = {}
            resp['status_code'] = -1
            resp['msg'] = 'attach images to bbs failure'
            return HttpResponse(json.dumps(resp), content_type="application/json")

        
'''

'''
def clearvote(req, bbsid):
    Method = req.method
    if Method == 'POST':
        print "clearvote"
        '''
        check current user is the one who post this bbs topic
        '''
        req_userid = User.objects.get(username=req.user.username).id
        author = BBS.objects.get(id=bbsid).author
        print req_userid
        print author.id
        if req_userid == author.id:
            return bbs.clear_vote(bbsid)
        else:
            resp = {}
            resp['status_code'] = -1
            resp['msg'] = "Failed to clear vote, as you are not author of this topic"
            response = HttpResponse(json.dumps(resp), content_type="application/json")
            return response


'''2019-04-03 16:49:03.568000 00:00 
 to2019-04-03 16:49:03.568000
'''
to_datetime = lambda x:x[0:26]
#to_datetime = lambda x:x[0:26]+('+')+x[27:32]
'''2019-04-03 16:49:03.568000 00:00 
 to2019-04-03 16:49:03.568000+00:00
'''

'''
根据lastupdatedate字段进行排序，获取groupid对应组的帖子分段
'''
def getbbsSeg(req, nseg):
    groupid = req.GET['groupid']
    nseg = int(nseg)
    sort = "-lastupdatedate"
    lastupdatedate = to_datetime(req.GET['lastupdatedate'])
    bbslist = []
    resp = {}
    try:
        readlist = BBS.objects.all().filter(groupid=groupid).order_by(sort)
        if lastupdatedate != "":            
            readlist = readlist.filter(lastupdatedate__lt=lastupdatedate)
        readlist = readlist[0:seglen]
        if len(readlist) == 0:
            print "bbs::readDBpagebylastupdatedate: [info] DB is read out!"        
            resp['nseg'] = nseg
            resp['groupid'] = groupid
            resp['status_code'] = -1
            resp['error_code'] = 2
            resp['bbslist'] = []
            return HttpResponse(json.dumps(resp), content_type="application/json")  
    except Exception, e:
            resp['nseg'] = nseg
            resp['groupid'] = groupid
            resp['status_code'] = -1
            resp['error_code'] = 1
            resp['bbslist'] = []
            return HttpResponse(json.dumps(resp), content_type="application/json")  
    bbslist = bbs.converToDictList(readlist)
    resp['nseg'] = nseg
    resp['status_code'] = 0
    resp['groupid'] = groupid
    resp['bbslist'] = bbslist
    str_bbslist = ""
    for i in range(len(bbslist)):
        str_bbslist = str_bbslist + str(bbslist[i]['id']) + ","
    str_bbslist = str_bbslist[0:len(str_bbslist) - 1]
    print "get result=" +str_bbslist
    #with open("test.txt", "a") as writefile:
    #    writefile.write(str_bbslist + "\n")
    return HttpResponse(json.dumps(resp), content_type="application/json")


'''
getlatestbbs
获取指定组最后一天更新的列表
'''
def getlatestbbs(req, nseg):
    groupid = req.GET['groupid']
    sort = "-lastupdatedate"
    resp = {}
    try:
        readlist = BBS.objects.all().filter(groupid=groupid).order_by(sort)
        if len(readlist) == 0:
            print "getlatestbbs:: [info] DB is read out!"        
            resp['nseg'] = nseg
            resp['groupid'] = groupid
            resp['status_code'] = -1
            resp['error_code'] = 2
            resp['bbslist'] = []
            return HttpResponse(json.dumps(resp), content_type="application/json")  
        else:
            tail = 0
            lastupdatedate = str(readlist[tail].lastupdatedate)[:11]
            while tail < len(readlist) and str(readlist[tail].lastupdatedate)[:11] == lastupdatedate:
                tail += 1
            print tail
            print len(readlist)
            bbslist = bbs.converToDictList(readlist[:tail])
            resp['nseg'] = nseg
            resp['status_code'] = 0
            resp['groupid'] = groupid
            resp['bbslist'] = bbslist
            str_bbslist = ""
            for i in range(len(bbslist)):
                str_bbslist = str_bbslist + str(bbslist[i]['id']) + ","
            str_bbslist = str_bbslist[0:len(str_bbslist) - 1]
            print "get result=" +str_bbslist
            return HttpResponse(json.dumps(resp), content_type="application/json")
    except Exception, e:
            print e
            resp['nseg'] = nseg
            resp['groupid'] = groupid
            resp['status_code'] = -1
            resp['error_code'] = 1
            resp['bbslist'] = []
            return HttpResponse(json.dumps(resp), content_type="application/json")  

'''
    getbbsAdvancedSearchSegDB1_v2
    从数据库里读第一页，大小为seglen
    postdatebegin_key:2019-04-03
    author_key,title_key,postdatebegin_key,postdateend_key任意条件非空串则为搜索条件，为空串时不过滤相应条件
'''
def getbbsAdvancedSearchSegDB(req, nseg):
    groups = req.GET['groups']
    grouplist = [int(groupid) for groupid in groups.split('#')]
    nseg = int(nseg)
    search_key = req.GET['search_key'].strip()
    customize_code = int(req.GET['customize_code'])
    author_key = req.GET['author_key']
    postdatebegin_key = req.GET['postdatebegin_key']
    postdateend_key = req.GET['postdateend_key']
    print "postdatebegin_key="
    print postdatebegin_key
    if postdatebegin_key != "":
        postdatebegin_key += " 00:00:00.000000"
    if postdateend_key != "":
        postdateend_key += " 23:59:59.000000"
    search_keys = []
    if len(search_key) > 0:
         search_keys = search_key.split(' ')
    print req.user.username
    resp = {}
    if len(grouplist) == 1:
        resp['groupid'] = grouplist[0]
    try:
        bbslist = bbs.getbbsAdvancedSearchSegDB(req.user.username, nseg, grouplist, customize_code, author_key, postdatebegin_key, postdateend_key, search_keys)
    except bbs.NoMoreDBtoRead:
            resp['nseg'] = nseg
            resp['status_code'] = -1
            resp['error_code'] = 2
            resp['bbslist'] = []
            return HttpResponse(json.dumps(resp), content_type="application/json")  
    except bbs.InvalidUser: #其他异常，如数据库匹配失败
            resp['nseg'] = nseg
            resp['status_code'] = -1
            resp['error_code'] = 3
            resp['bbslist'] = []
            return HttpResponse(json.dumps(resp), content_type="application/json")  
    resp['nseg'] = nseg
    resp['status_code'] = 0
    resp['bbslist'] = bbslist
    str_bbslist = ""
    for i in range(len(bbslist)):
        str_bbslist = str_bbslist + str(bbslist[i]['id']) + ","
    str_bbslist = str_bbslist[0:len(str_bbslist) - 1]
    print "get result=" +str_bbslist
    #with open("test.txt", "a") as writefile:
    #    writefile.write(str_bbslist + "\n")
    return HttpResponse(json.dumps(resp), content_type="application/json")


def getbbsSeg_v2(req, nseg):
    print "req.headers="
    print req.META.get("header key")
    logging.info("receive getbbsSeg_v2 request")
    nseg = int(nseg)
    assert(nseg >=1)
    #cachetime = to_datetime(req.GET['cachetime'])
    cachestart = int(req.GET['cachestart'])
    group = req.GET['groupid']
    sort = "-lastupdatedate"
    resp = {}
    if cachestart == -1:
        assert(nseg > 1)
        lastupdatedate = req.GET['lastupdatedate']
        print "lastupdatedate="
        print lastupdatedate
        try:
            status_code, group, cachetime, next_cachestart, bbslist = bbs.getbbsGroupSeg_byLastupdatedatefromDB(group, lastupdatedate)
        except bbs.NoMoreDBtoRead:
            resp = {}
            resp['nseg'] = nseg
            resp['groupid'] = group
            resp['status_code'] = -1
            resp['error_code'] = 2
            return HttpResponse(json.dumps(resp), content_type="application/json")    
        resp['nseg'] = nseg
        resp['status_code'] = status_code
        resp['cachestart'] = -1
        resp['groupid'] = group
        resp['bbslist'] = bbslist
        str_bbslist = ""
        for i in range(len(bbslist)):
            str_bbslist = str_bbslist + str(bbslist[i]['id']) + ","
        str_bbslist = str_bbslist[0:len(str_bbslist) - 1]
        print "get result=" +str_bbslist
        #with open("test.txt", "a") as writefile:
        #    writefile.write(str_bbslist + "\n")
        return HttpResponse(json.dumps(resp), content_type="application/json")
    elif cachestart >= 0:
        cachetime = to_datetime(req.GET['cachetime'])
        if nseg == 1:
            assert(cachestart == 0)
            try:
                status_code, group, cachetime, next_cachestart, bbslist = bbs.getbbsGroupSeg1_v2(group)        
            except bbs.NoMoreDBtoRead:
                resp = {}
                resp['nseg'] = nseg
                resp['groupid'] = group
                resp['status_code'] = -1
                resp['error_code'] = 2
                return HttpResponse(json.dumps(resp), content_type="application/json")
            resp['nseg'] = nseg
            resp['status_code'] = status_code
            resp['cachetime'] = str(cachetime)
            resp['cachestart'] = next_cachestart
            resp['groupid'] = group
            resp['bbslist'] = bbslist
            str_bbslist = ""
            for i in range(len(bbslist)):
                str_bbslist = str_bbslist + str(bbslist[i]['id']) + ","
            str_bbslist = str_bbslist[0:len(str_bbslist) - 1]
            #with open("test.txt", "a") as writefile:
            #    writefile.write(str_bbslist + "\n")
            print "get result=" +str_bbslist

            return HttpResponse(json.dumps(resp), content_type="application/json")
        elif nseg > 1:
            try:
                status_code, group, cachetime, next_cachestart, bbslist = bbs.getbbsGroupSeg_throughCache(cachetime, cachestart,group,sort)
            except cache.CacheDroppedRequested: #服务器缓存已更新
                resp = {}
                resp['nseg'] = nseg
                resp['groupid'] = group
                resp['status_code'] = -1
                resp['error_code'] = 1
                resp['cachetime'] = cachetime  #返回客户端发送来的旧的cachetime,客户端后续使用过期的cachetime发起同步请求
                resp['cachestart'] = cachestart
                return HttpResponse(json.dumps(resp), content_type="application/json")

            except bbs.NoMoreDBtoRead:
                resp = {}
                resp['nseg'] = nseg
                resp['groupid'] = group
                resp['status_code'] = -1
                resp['error_code'] = 2
                return HttpResponse(json.dumps(resp), content_type="application/json")

            resp['nseg'] = nseg
            resp['status_code'] = status_code
            resp['cachestart'] = next_cachestart
            resp['groupid'] = group
            resp['bbslist'] = bbslist
            resp['cachetime'] = str(cachetime)
            str_bbslist = ""
            for i in range(len(bbslist)):
                str_bbslist = str_bbslist + str(bbslist[i]['id']) + ","
            str_bbslist = str_bbslist[0:len(str_bbslist) - 1]
            print "get result=" +str_bbslist
            #with open("test.txt", "a") as writefile:
            #    writefile.write(str_bbslist + "\n")
            return HttpResponse(json.dumps(resp), content_type="application/json")


def updateCache(req):
    group = str(req.POST['groupid'])
    print group
    print req.user.username
    cache.bbsCache.updateCache(group)
    resp = {}
    return HttpResponse(json.dumps(resp), content_type="application/json")

def syncserverbbscache(req, nseg):
    print req.POST
    logging.info("receive sync request")
    groupid = req.POST['groupid']
    cachestart = int(req.POST['cachestart']) 
    cachetime = to_datetime(req.POST['cachetime'])
    print "syncserverbbscache:cachetime=" + req.POST['cachetime']
    print "syncserverbbscache:cachetime=" + cachetime
    try:
        cachetime, cachestart = cache.bbsCache.synccache_withMutex(str(groupid), cachetime, cachestart)
    except cache.UpdatingCacheCofflict:
        resp = {}
        resp['nseg'] = nseg
        resp['groupid'] = groupid
        resp['status_code'] = -1
        resp['error_code'] = 3
        return HttpResponse(json.dumps(resp), content_type="a0pplication/json")
    resp = {}
    resp['nseg'] = nseg
    resp['groupid'] = groupid
    resp['status_code'] = 2
    resp['error_code'] = 0
    resp['cachetime'] = str(cachetime)
    resp['cachestart'] = cachestart
    return HttpResponse(json.dumps(resp), content_type="a0pplication/json")

def getlistwuyetongzhiOnesegFromBasebbsId(req, fromid, n):  #the nth segment of bbslist
    #groupid = req.GET['groupid']
    #sorting = req.GET['sorting']
    return bbs.getlistwuyetongzhiOnesegFromBasebbsId(req, fromid, n)

def getlistwuyetongzhiTop(req, n):  #the nth segment of bbslist
    groups = req.GET['groupid'].split('#')
    groups = [int(group) for group in groups]
    sorting = req.GET['sorting']
    return bbs.getlistwuyetongzhiTop(req, n, groups, sorting)

def pre_viewdetail(req, id):
    print req.user.is_authenticated()
    username = req.user.username
    isable, isquestion = bbs.pre_viewdetail(req, id)
    status_code = 0
    if isable == True:
        status_code = 0
    else:
        status_code = -1
    resp = {}
    resp['status_code'] = status_code
    resp['isquestion'] = isquestion
    resp['Msg'] = 'user is in group of this bbs'
    return HttpResponse(json.dumps(resp), content_type="application/json")

def getarticledetail(req, id):
    #print req.session.keys()
    print "views.getarticledetail..."
    #print req.META
    print "req.user.username=" + req.user.username
    return  bbs.getarticledetail(req, id)  

class DianZanButton(forms.Form):
    id = forms.CharField(label='文章ID',max_length=10)		
def dianzanarticle(req):
    Method = req.method
    if Method == 'POST':
        if req.user.is_authenticated():
            username = req.user.username
            dzbtn = DianZanButton(req.POST)
            resp = {}
            if dzbtn.is_valid():
                print "qqqqqqqqqqqqqqqqqqq"
                print req.user.username
                id = dzbtn.cleaned_data['id']
                if bbs.hasUserDianzan(req.user.username, id):
                    resp['status_code'] = 0
                    resp['msg'] = "can not repeat dianzan"
                    response = HttpResponse(json.dumps(resp), content_type="application/json")
                    return response
                article = BBS.objects.filter(id=id).get()
                user = User.objects.get(username=username)
                article.dianzan.add(user)        
                resp['status_code'] = 0
                resp['msg'] = "dianzan successfully"
                resp['dianzan'] = inc_dianzancount(username, id)
                response = HttpResponse(json.dumps(resp), content_type="application/json")
                return response
        else:
            resp['status_code'] = -1
            resp['msg'] = "unauthorized user"
            return HttpResponse(json.dumps(resp), content_type="application/json")

def inc_viewcount(id):
    article = BBS.objects.filter(id=id).get()
    viewcount = article.viewcount
    print "inc_viewcount::viewcount:"
    print article.viewcount
    article.viewcount = viewcount + 1
    article.save()

def inc_dianzancount(username, id):
    article = BBS.objects.filter(id=id).get()
    dianzancount = article.dianzancount
    print "inc_dianzancount::dianzancount:"
    print article.dianzancount
    article.dianzancount = dianzancount + 1
    article.save()	
    return article.dianzancount


def modifycontent(req, id):
    if req.method == 'POST':
        username = req.user.username
        bbs = BBS.objects.get(id=id)
        resp = {}
        resp['status_code'] = -1
        resp['title_modified_date'] = ""
        resp['content_modified_date'] = ""
        modified_date = str(datetime.datetime.now())[:19]
        print "------------------------"
        print dict(req.POST).has_key('title')
        print req.POST.has_key('content')
        nModify= 0
        try:
            if req.POST.has_key('title'):
                nModify+= 1
                title = req.POST['title']
                print "T11111111111111111"
                
                title_modified_dates_earlier = bbs.title_modified_dates
                print "T222222222222222222"
                if title_modified_dates_earlier is None:
                    title_modified_dates_earlier = ""
                if title_modified_dates_earlier == "":
                    title_modified_dates = title_modified_dates_earlier + modified_date
                else:
                    title_modified_dates = title_modified_dates_earlier + '#' + modified_date
                bbs.title = title
                bbs.title_modified_dates = title_modified_dates

                resp['title_modified_date'] = modified_date
            if req.POST.has_key('content'):
                nModify+= 1
                content = req.POST['content']
                print "T333333333333333333"
                print "T33333333333333333"
                content_modified_dates_earlier = bbs.content_modified_dates
                print "T4444444444444444"
                if content_modified_dates_earlier is None:
                    content_modified_dates_earlier = ""
                if content_modified_dates_earlier == "":
                    content_modified_dates = content_modified_dates_earlier + modified_date
                else:
                    content_modified_dates = content_modified_dates_earlier + '#' + modified_date
                    print "T5555555555555555555"
                bbs.content = content
                bbs.content_modified_dates = content_modified_dates
                print "T66666666666666666666"

                resp['content_modified_date'] = modified_date
            if req.POST.has_key('newopts'):
                print "7777777777777777"
                nModify+= 1
                content_modified_dates_earlier = bbs.content_modified_dates
                if content_modified_dates_earlier is None:
                    content_modified_dates_earlier = ""
                if content_modified_dates_earlier == "":
                    content_modified_dates = content_modified_dates_earlier + modified_date
                else:
                    content_modified_dates = content_modified_dates_earlier + '#' + modified_date
                bbs.content_modified_dates = content_modified_dates
                print "88888888888888888888888"
                '''
                NOTICE!!! use req.POST['newopts] instead of dict(req.POST)['newopts'])
                    The earlier gets xxx, the latter gets [u'xxx']
                '''
                newoptsstr = req.POST['newopts']
                print "req.POST[newopts]=" + req.POST['newopts']
                print "newoptsstr=" + newoptsstr
                print "8181818181818181818181"
                optsstr = ""
                optsstr = bbs.vote_options + '#'
                print "828282828282822882"
                optsstr += newoptsstr
                print "optsstr=" + optsstr
                bbs.vote_options = optsstr
                print "838383838383838383"
                resp['content_modified_date'] = modified_date
            if nModify> 0:
                print "999999999999999999"
                bbs.save()
            print "..............."
        except:
            print "modify object failed!"
            resp['status_code'] = -1
            return HttpResponse(json.dumps(resp), content_type="application/json")

        resp['status_code'] = 0
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        return response

# 图片上传函数
def uploadImg(req): 
    if req.method == 'POST':
        img = Img(img_url=request.FILES.get('img'), text=req.POST)
        img.save()

seglen = 10
def getHotTopics(req, nseg):
    if req.method != 'GET':
        pass
    rwLock = RWLock()
    rwLock.read_acquire()
    resp = {}
    resp['data'] = []
    resp['nseg'] = int(nseg)
    '''深拷贝'''
    ncount = 0
    if len(hotTopics.cacheTopics) < int(nseg)*seglen:
        ncount = len(hotTopics.cacheTopics) - (int(nseg)-1)*seglen
    else:
        ncount = seglen
    for i in range(ncount):
        resp['data'].append(hotTopics.cacheTopics[(int(nseg)-1)*seglen + i])
    rwLock.read_release()
    if len(resp['data']) == 0:
        resp['status_code'] = -1
        resp['error_code'] = 2
        return HttpResponse(json.dumps(resp), content_type="application/json")
    else:
        resp['status_code'] = 0
        print resp
        return HttpResponse(json.dumps(resp), content_type="application/json")


def Singleton(cls):
    _instance = {}

    def _singleton(*args, **kargs):
        if cls not in _instance:
            _instance[cls] = cls(*args, **kargs)
        return _instance[cls]

    return _singleton

import threading
class RWLock(object):
    def __init__(self):
        self.rlock = threading.Lock()
        self.wlock = threading.Lock()
        self.reader = 0
    def write_acquire(self):
        self.wlock.acquire()
    def write_release(self):
        self.wlock.release()    

    def read_acquire(self):
        self.rlock.acquire()
        self.reader += 1
        if self.reader == 1:
            self.wlock.acquire()
        self.rlock.release()
    def read_release(self):
        self.rlock.acquire()
        self.reader -= 1
        if self.reader == 0:
            self.wlock.release()
        self.rlock.release()

@Singleton
class HotTopics:
    def __init__(self):
        self.rwLock = RWLock()
        self.cacheTopics = []
        self.MaxTribeTopics = 50
    '''
    updateHotTopics
    从公开组里面选择回复量大的若干个记录
    '''
    def updateHotTopics(self):
        self.rwLock.write_acquire()
        self.cacheTopics = []
        import datetime
        print str(datetime.datetime.now())
        hotTopics_json = []
        hotTopicsTemp = []
        topPublicgroups = Group.objects.filter(isprivate=False).values()[0:self.MaxTribeTopics]
        hotTopics = []
        for group in topPublicgroups:
            bbs_queries = BBS.objects.filter( Q(groupid=group['id']) & Q(ncomments__gt=0) ).order_by('-lastupdatedate').values()
            for bbsrec in bbs_queries:
                hotTopics_json.append(bbsrec)
                print str(bbsrec['id']) + ":" + bbsrec['title']
        hotTopicsTemp = [bbs_json['id'] for bbs_json in hotTopics_json]
        #转换为列表 hotTopics
        for topic in hotTopics_json:
            authorname = BBS.objects.get(id=topic['id']).author.username
            groupname = Group.objects.get(id = topic['groupid']).gpname
            hotTopics.append({
                        'title':topic['title'],
                        'authorname':authorname,
                        'createdate':str(topic['createdate']),
                        'viewcount':topic['viewcount'],
                        'lastupdatedate':str(topic['lastupdatedate']),
                        'lastupdateuser':topic['lastupdateuser'],
                        'groupid':topic['groupid'],
                        'groupname':groupname,
                        'isvote':topic['vote_options'] is not None,
                        'question_issolved':topic['question_issolved'],
                        'id':topic['id']
                    })
        '''如果有回复的帖子数量较多，则截取一部分'''
        ncount = self.MaxTribeTopics - len(hotTopics)
        print "ncount=" + str(ncount)
        if ncount < 0:
            hotTopics = hotTopics[0:self.MaxTribeTopics]
        '''如果有回复的帖子数量较少，则添加最新更新的帖子'''
        if ncount > 0:
            morebbslist = []
            bbs_values = []
            recommendPublicgroups = Group.objects.filter(isprivate=False).values()[0:self.MaxTribeTopics]
            if len(recommendPublicgroups) > 0:
                for group in recommendPublicgroups:
                    bbs_values += BBS.objects.filter(groupid=group['id']).order_by('-lastupdatedate').values()[0:self.MaxTribeTopics*3]
                bbs_values = sorted(bbs_values, key=lambda bbs : bbs['lastupdatedate'], reverse=True)[0:self.MaxTribeTopics*3] #根据lastupdatedate降序排列，取前面部分元素
                for topic in bbs_values:
                    authorname = BBS.objects.get(id=topic['id']).author.username
                    groupname = Group.objects.get(id = topic['groupid']).gpname
                    if topic['id'] not in hotTopicsTemp:
                        morebbslist.append({
                                'title':topic['title'],
                                'authorname':authorname,
                                'createdate':str(topic['createdate']),
                                'viewcount':topic['viewcount'],
                                'lastupdatedate':str(topic['lastupdatedate']),
                                'lastupdateuser':topic['lastupdateuser'],
                                'groupid':topic['groupid'],
                                'groupname':groupname,
                                'isvote':topic['vote_options'] is not None,
                                'question_issolved':topic['question_issolved'],
                                'id':topic['id']
                            })
                if len(morebbslist) > 0:
                    i = 0
                    n = 0
                    while n < ncount and i < len(morebbslist):
                        hotTopics.append(morebbslist[i])
                        n += 1
                        i += 1
        self.cacheTopics = hotTopics
        print self.cacheTopics
        print len(self.cacheTopics)
        print str(datetime.datetime.now())

        self.rwLock.write_release()

#hotTopics = HotTopics()

def test(req, n):
        resp = {}
        resp['status_code'] = 0
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        return response

'''
can not import from Group.views
'''
def isUserGroupMember(username, groupid):
    user = User.objects.get(username=username)
    groups_queries = user.groups.all().values()
    print "isUserGroupMember"
    print Group.objects.get(id=groupid).gpname
    usergroupids = [group['id'] for group in groups_queries]
    print usergroupids
    if groupid in usergroupids:
        print str(groupid)+"True"
        return True
    else:
        print str(groupid)+"False"
        return False