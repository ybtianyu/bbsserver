# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render
from django import forms
import datetime
import time
import math
from django.utils.timezone import utc
import json
import django.core.serializers
from django.http import HttpResponseRedirect,HttpResponse, JsonResponse
from django.contrib.auth.models import Permission
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth.decorators import login_required
from BBS.models import BBS
from Image.models import Image
from Image.views import getImgPath
from Users.models import User
from BBS.models import is_user_in_vote_members
from BBS.views import isCommonGroup
from BBS.views import isUserGroupMember as isUserGroupMember
from Group.models import Group
from PrivateGroupConfig.models import PrivateGroupConfig
from django.db.models import Q
import cache
import logging  
logging.basicConfig(level=logging.DEBUG,  
                    format='%(asctime)s %(filename)s[line:%(lineno)d] %(levelname)s %(message)s',  
                    datefmt='%a, %d %b %Y %H:%M:%S',  
                    filename='test.log',  
                    filemode='w')

def getdatetime(bbsdb):
    if bbsdb.storydate is not None:
        return bbsdb.storydate
    else:
        return bbsdb.createdate

class PostForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)
    title = forms.CharField(label='标题', max_length=128)
    groupid = forms.IntegerField(label='组标识')
    content = forms.CharField(label='正文', max_length=128)

class PostVoteBBSForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)
    title = forms.CharField(label='标题', max_length=128)
    content = forms.CharField(label='正文', max_length=128)
    vote_options = forms.CharField(label='投票选项', max_length=128)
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

def postbbs_withMutex(req):		
    print "debug  postbbs_withMutex  11111111"
    group = req.POST['groupid']
    '''cache更新的互斥检测'''
    try:
        if cache.bbsCache.caches[group].isupdating == True:
            print "bbs::postbbs_withMutex:Mutex while 1..."
            logging.info("bbs::postbbs_withMutex:Mutex while 1...")
    except Exception:
        print "debug  postbbs_withMutex  eeeeeeeeeeeeee"
    print "debug  postbbs_withMutex  22222222222"
    while cache.bbsCache.caches[group].isupdating == True:
        print "debug postbbs_withMutex 3333333333"
        pass
    print "debug  postbbs_withMutex  44444444444"
    if cache.bbsCache.caches[group].isupdating == False:
        print "debug postbbs_withMutex 5555555555555"
        return postbbs(req)
    else:
        print "debug postbbs_withMutex 66666666666"
        while cache.bbsCache.caches[group].isupdating == True:
            print "bbs::postbbs_withMutex:Mutex while 2..."
            logging.info("postbbs_withMutex:while 2...")
        return postbbs(req)

#@login_required       
def postbbs(req):
    print "bbs.postbbs"
    group = req.POST['groupid']

    Method = req.method
    if Method == 'POST':
        print "postbbs"
        title = req.POST['title']
        groupid = int(req.POST['groupid'])
        content = req.POST['content']
        username = req.user.username
        resp = {}
        #form = PostForm(req.POST)
        #if form.is_valid():# and req.user.is_authenticated():
        '''安全性验证'''
        isallowed = False
        if isUserGroupMember(username, groupid):
            isallowed = True
        print "isallowed="
        print isallowed
        if isallowed == True:
            print "form is valid"
            print "username:" + username
            print User.objects.get(username=username)
            author = User.objects.get(username=username) #User(username='tianyu', password='123456')
            viewcount = 0
            dianzancount = 0
            createdate =datetime.datetime.now()#datetime.datetime.now() #datetime.datetime.now().strftime('%Y-%m-%d %H-%M-%S')
            print title
            print content
            print author
            print str(author.last_login)
            print createdate
            bbsid = -1
            group = str(groupid)
            print "1111111111111111111111111"
            bbs = BBS.objects.create(title=title, groupid=groupid,content=content, author=author, viewcount=0, dianzancount=0, ncomments=0, createdate=createdate, lastupdatedate=createdate, lastupdateuser=username)
            bbsid = bbs.id
            print "2222222222222222222222"
            
            print "33333333333333333"
            logging.info("postbbs done")
            return bbsid

def postquestion_withMutex(req):		
    group = req.POST['groupid']
    '''cache更新的互斥检测'''
    if cache.bbsCache.caches[group].isupdating == True:
        print "bbs::postquestion_withMutex:Mutex while 1..."
        logging.info("bbs::postquestion_withMutex:Mutex while 1...")
    while cache.bbsCache.caches[group].isupdating == True:
        pass
    if cache.bbsCache.caches[group].isupdating == False:
        return postquestion(req)
    else:
        while cache.bbsCache.caches[group].isupdating == True:
            print "bbs::postquestion_withMutex:Mutex while 2..."
            logging.info("postquestion_withMutex:while 2...")
        return postquestion(req)
#@login_required       
def postquestion(req):
    group = req.POST['groupid']
    Method = req.method
    if Method == 'POST':
        print "postquestion"
        title = req.POST['title']
        groupid = int(req.POST['groupid'])
        content = req.POST['content']
        username = req.user.username        
        resp = {}
        #form = PostForm(req.POST)
        #if form.is_valid():# and req.user.is_authenticated():
        '''安全性验证'''
        isallowed = False
        if isUserGroupMember(username, groupid):
            isallowed = True
        if isallowed == True:
            print "form is valid"
            print "username:" + username
            print User.objects.get(username=username)
            author = User.objects.get(username=username) #User(username='tianyu', password='123456')
            viewcount = 0
            dianzancount = 0
            createdate =datetime.datetime.now()#datetime.datetime.now() #datetime.datetime.now().strftime('%Y-%m-%d %H-%M-%S')
            print title
            print content
            print author
            print str(author.last_login)
            print createdate
            bbsid = -1
            group = str(groupid)
            
            bbs = BBS.objects.create(title=title, groupid=groupid,content=content, author=author, viewcount=0, dianzancount=0, ncomments=0, createdate=createdate, lastupdatedate=createdate, lastupdateuser=username, question_issolved=0)
            bbsid = bbs.id
            logging.info("postquestion done")
            return bbsid

def postvotebbs_withMutex(req):		
    group = req.POST['groupid']
    '''cache更新的互斥检测'''
    if cache.bbsCache.caches[group].isupdating == True:
        print "bbs::postvotebbs_withMutex:Mutex while 1..."
        logging.info("bbs::postvotebbs_withMutex:Mutex while 1...")
    while cache.bbsCache.caches[group].isupdating == True:
        pass
    if cache.bbsCache.caches[group].isupdating == False:
        return postvotebbs(req)
    else:
        while cache.bbsCache.caches[group].isupdating == True:
            print "bbs::postvotebbs_withMutex:Mutex while 2..."
            logging.info("postvotebbs_withMutex:while 2...")
        return postvotebbs(req)

#@login_required       
def postvotebbs(req):
    Method = req.method
    if Method == 'POST':
        print "postvotebbs"
        print req.POST
        resp = {}
        form = PostVoteBBSForm(req.POST)
        #if form.is_valid():# and req.user.is_authenticated():
        title = req.POST['title']
        groupid = int(req.POST['groupid'])
        content = req.POST['content']
        username = req.user.username
        vote_members = req.POST['vote_members']
        vote_rlt = '{}'
        vote_options_list = req.POST['vote_options'].split('#')
        print "vote_options_list=" 
        print vote_options_list
        print "vote_members="
        print vote_members 
        print "form is valid"
        print "username:" + username
        '''安全性验证'''
        isallowed = False
        if isUserGroupMember(username, groupid):
            isallowed = True
        if isallowed == True:
            print User.objects.get(username=username)
            author = User.objects.get(username=username) #User(username='tianyu', password='123456')
            viewcount = 0
            dianzancount = 0
            createdate =datetime.datetime.now()#datetime.datetime.now() #datetime.datetime.now().strftime('%Y-%m-%d %H-%M-%S')
            print title
            print content
            print author
            print str(author.last_login)
            print createdate
            #把list转换为字符串
            vote_options = ""
            for option in vote_options_list:
                vote_options += option
                vote_options += "#"
            vote_options = vote_options[0:len(vote_options)-1]
            print "vote_options="
            print vote_options
            print "username:" + username
            print User.objects.get(username=username)
            author = User.objects.get(username=username) #User(username='tianyu', password='123456')
            viewcount = 0
            dianzancount = 0
            createdate =datetime.datetime.now() #datetime.datetime.now().strftime('%Y-%m-%d %H-%M-%S')
            print title
            print content
            print author
            print createdate
            bbsid = -1
            if vote_options != "":
                bbs = BBS.objects.create(title=title, groupid=groupid,content=content, author=author, viewcount=0, dianzancount=0, ncomments=0, createdate=createdate, lastupdatedate=createdate, lastupdateuser=username, vote_members=vote_members, vote_options=vote_options, vote_rlt=vote_rlt)
            else:
                bbs = BBS.objects.create(title=title, groupid=groupid,content=content, author=author, viewcount=0, dianzancount=0, ncomments=0, createdate=createdate, lastupdatedate=createdate, lastupdateuser=username)
            bbsid = bbs.id                
            return bbsid

BBS_TABS = {}
BBS_TABS['SICHUAN'] = BBS

def _getindexByid(bbslist, id):
    print "_getindexByid:id="
    print id
    print "len(bbslist)="
    print len(bbslist)
    print "bbslist[0].id=" + str(bbslist[0].id)
    print "bbslist[1].id=" + str(bbslist[1].id)
    print "bbslist[2].id=" + str(bbslist[2].id)
    for i in range(len(bbslist)):
    #    print i
    #    print bbslist[i].id
        if id == str(bbslist[i].id):
            print "_getindexByid:id matched"
            return i
    return 0

def converToDictList(bbslist):
            bbsdictlist = []
            for bbs in bbslist:
                authorname = bbs.author.username
                bbsdictlist.append({
                    'title':bbs.title,
                    'authorname':authorname,
                    'createdate':str(bbs.createdate)[:19],
                    'viewcount':bbs.viewcount,
                    'lastupdatedate':str(bbs.lastupdatedate)[:19],
                    'lastupdateuser':bbs.lastupdateuser,
                    'groupid':bbs.groupid,
                    'isvote':bbs.vote_options is not None,
                    'question_issolved':bbs.question_issolved,
                    'id':bbs.id
                }
             )
            return bbsdictlist
'''
getlistwuyetongzhiOnesegFromBasebbsId
  get the nth segment of bbslist, from baseid of createdate-descended query of bbs
  baseid is meanwhile on the Ionic App the id of top rec
'''
def getlistwuyetongzhiOnesegFromBasebbsId_v1(req, baseid, n):  
    assert(n > 0);
    print "getlistwuyetongzhiOnesegFromBasebbsId:baseid="
    print baseid
    Method = req.method
    if Method == 'GET':
        bbsdictlist = []
        max_seg = math.ceil(float(BBS.objects.count()) / seglen) 
        print "getlistwuyetongzhiOnesegFromBasebbsId:n"
        print n
        print "getlistwuyetongzhiOnesegFromBasebbsId:max_seg"
        print max_seg
        if int(n) <= max_seg:            
            offset = 0
            '''
            offset is updated index of parameter baseid, considering there might be new post
            '''
            bbslist = BBS.objects.all().order_by('-createdate')
            if baseid == 0:
                offset = 0
            else:
                offset = _getindexByid(bbslist, baseid)
            print "getlistwuyetongzhiOnesegFromBasebbsId:offset="
            print offset
            '''
            Now query from offset...
            '''
            bbslist = BBS.objects.all().order_by('-createdate')[offset+(int(n)-1)*seglen:(offset+int(n)*seglen)]
            print "bbslist="
            print bbslist
            bbsdictlist = converToDictList(bbslist)
        else:
            print "reached end of database record"
        resp = {}
        resp['status_code'] = 0
        resp['bbslist'] = bbsdictlist
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        response["Access-Control-Allow-Origin"] = "*" 
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        response["Access-Control-Max-Age"] = "1000"
        response["Access-Control-Allow-Headers"] = "*"
        #resp = django.core.serializers.serialize("json",resp)
        return response

'''
getlistwuyetongzhiOnesegFromBasebbsId
  get the nth segment of bbslist, from baseid of createdate-descended query of bbs
  As there might have been some new post, index of baseid would change in new query.
  Assumming that the number of new posts does not exceed segment definition, this 
  procedure gets one more segments of records than n-segments length records. 
  Then, it retrieves the right one-segment length records.
  baseid is meanwhile on the Ionic App the id of top rec
'''
'''
可以缓存BBS.objects.all().order_by('-createdate')[0:(int(n)+1)*seglen]，如果采用缓存，计算offset调用函数_getindexByid也使用缓存的bbslist,而不重新查询数据库
'''
def getlistwuyetongzhiOnesegFromBasebbsId(req, baseid, n):  
    assert(n > 0);
    print "getlistwuyetongzhiOnesegFromBasebbsId:baseid="
    print baseid
    Method = req.method
    final_bbs_list = []
    if Method == 'GET':
        bbsdict_list = []
        max_seg = math.ceil(float(BBS.objects.count()) / seglen) 
        print "getlistwuyetongzhiOnesegFromBasebbsId:n"
        print n
        print "getlistwuyetongzhiOnesegFromBasebbsId:max_seg"
        print max_seg
        if int(n) <= max_seg:            
            offset = 0
            '''
            Assumming that the number of new posts does not exceed segment definition, this 
            procedure gets records of n+1 segments length.
            '''
            bbslist = BBS.objects.all().order_by('-createdate')[0:(int(n)+1)*seglen]
            offset = _getindexByid(bbslist, baseid)
            print "getlistwuyetongzhiOnesegFromBasebbsId:offset="
            print offset
            print "bbslist="
            print bbslist
            '''
            Now filter the right one-segment length data
            '''            
            
            bbsdict_list = converToDictList(bbslist)
            final_bbs_list = bbsdict_list[offset+(int(n)-1)*seglen : offset+(int(n))*seglen]
            print "print final_bbs_list title"
            for bbs in final_bbs_list:
                print bbs['title']
        else:
            print "reached end of database record"
        resp = {}
        resp['status_code'] = 0
        resp['bbslist'] = final_bbs_list
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        response["Access-Control-Allow-Origin"] = "*" 
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        response["Access-Control-Max-Age"] = "1000"
        response["Access-Control-Allow-Headers"] = "*"
        #resp = django.core.serializers.serialize("json",resp)
        return response


def getlistwuyetongzhiTop(req, n, groups, sorting):  #the nth segment of bbslist, starting from 0, each segment contains seglen bbs article
    Method = req.method
    if Method == 'GET':
        bbsdictlist = []
        queryscope = str(0) + ":" + str(n)
        bbslist = BBS_TABS['SICHUAN'].objects.filter(groupid__in=groups).order_by(sorting)[0:int(n)*seglen]	
        print "bbslist="
        print bbslist
        bbsdictlist = converToDictList(bbslist)
        resp = {}
        resp['status_code'] = 0
        resp['bbslist'] = bbsdictlist
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        response["Access-Control-Allow-Origin"] = "*" 
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        response["Access-Control-Max-Age"] = "1000"
        response["Access-Control-Allow-Headers"] = "*"
        #resp = django.core.serializers.serialize("json",resp)
        return response

def getbbsAdvancedSearchSegDB(requser, nseg, groups, customize_code, author_key, postdatebegin_key, postdateend_key, search_keys):
    return getbbsAdvancedSearchSegDB_impl(requser, nseg, groups, customize_code, author_key, postdatebegin_key, postdateend_key, search_keys)

'''
在服务器上读第nseg次数据
异常发生：
  当读cache时，检测到缓存已更新。CacheDroppedRequested
'''
def getbbsSeg_v2(req, nseg, cachetime, cachestart, group, sort, lastupdatedate=""):
    print cachetime
    print cachestart
    print group
    assert(nseg > 0)
    bbslist = []
    next_cachestart = []
    print "bbs::getbbsSeg_v2:nseg=" + str(nseg)
    print "bbs::getbbsSeg_v2:cachetime=" + cachetime
    assert(nseg >=1)
    if cachestart == -1:
        assert(nseg > 1)
        status_code, group, cachetime, next_cachestart, bbslist = getbbsGroupSeg_byLastupdatedatefromDB(group, lastupdatedate)
        return status_code, group, cachetime, next_cachestart, bbslist
    elif cachestart >= 0:
        if nseg == 1:
            assert(cachestart == 0)
            status_code, group, cachetime, next_cachestart, bbslist = getbbsGroupSeg1_withMutex_v2(group)        
            return status_code, group, cachetime, next_cachestart, bbslist
        elif nseg > 1:
            status_code, group, cachetime, next_cachestart, bbslist = getbbsGroupSeg_throughCache(cachetime, cachestart,group,sort)
            return status_code, group, cachetime, next_cachestart, bbslist
'''
读一个组
cache.bbsCache.cachestart:从缓存的该偏移位置读groups组的记录，读一页的数据，读数据对数据进行筛选，去掉newpost_ids，update_ids的记录。如果读到缓存结束不够一页，返回不够一页的数据
返回下一次客户请求读缓存的cache.bbsCache.cachestart,-1表示缓存已读完，缓存不可用
'''   
def getbbsGroupSeg_throughCache(cachetime, cachestart, group, sort):  
            logging.info("---------------------------Multiply Process -----------------------------")
            import os
            logging.info(str(os.getpid())) 
            
            logging.info("bbsCache Addr=")
            logging.info(id(cache.bbsCache))
            
            assert(cachestart >= 0)
            try:
                status_code, group, cachetime, cachestart, bbs_dict_list = cache.bbsCache.getbbsGroupSegfromCache(cachetime, cachestart, group, sort)
                assert(status_code==0)
                return status_code, group, cachetime, cachestart, bbs_dict_list
            except cache.CacheDroppedRequested:
                print "bbs::getbbsGroupSeg_throughCache: [info]: requested cache has been deleted!"
                raise cache.CacheDroppedRequested

'''
从DB读数据，从DB第一条记录为基准，读第nseg个页面数据，以nseg-1个页面大小为起始偏移位置
'''
class NoMoreDBtoRead(Exception):
    pass

class InvalidUser(Exception):
    pass
def filterCustomization(bbslist, customize_code, requser, author_key):
    #print "requser="
    #print requser
    #print len(bbslist)
    try:
        if customize_code == 0:   #所有人的
            return bbslist
        elif customize_code == 1: #按作者搜
            if author_key != "":
                user = User.objects.filter(username=author_key).get()
                return bbslist.filter(author=user)
            else:
                return bbslist
        elif customize_code == 2: #我发的贴
            user = User.objects.filter(username=requser).get()
            return bbslist.filter(author=user)
        elif customize_code == 3: #我提的问
            user = User.objects.filter(username=requser).get()
            return bbslist.filter(author=user).filter(Q(question_issolved=0) | Q(question_issolved=1) )
        elif customize_code == 4: #我解答的
            pass
            user = User.objects.filter(username=requser).get()
            #user.question_resolvedby_set.all()
            return bbslist.filter(author=user).filter(question_issolved=1)
    except Exception:
        raise InvalidUser
        
def getbbsAdvancedSearchSegDB_impl(requser, nseg, groups, customize_code, author_key, postdatebegin_key, postdateend_key, search_keys):
    searchseglen = 10
    print "lastupdatedate="
    print customize_code
    print "author_key=" + author_key
    print "search_keys="
    print search_keys
    bbs_dict_list = []
    pickedlist = []
    totalquerylist = []
    rltlist = []
    for groupid in groups:
        #print '----------'
        #print groupid
        readlist = BBS.objects.all().filter(groupid=groupid)
        if postdatebegin_key != "":
            readlist = readlist.filter(createdate__gte=postdatebegin_key)
        if postdateend_key != "":
            readlist = readlist.filter(createdate__lte=postdateend_key)
        customedlist = filterCustomization(readlist, customize_code, requser, author_key)
        #print len(customedlist)
        if len(search_keys) == 1:
            rltlist += customedlist.filter(Q(title__icontains=search_keys[0]) | Q(content__icontains=search_keys[0]))
        elif len(search_keys) > 1:
            '''下面的for循环里，先后在标题和内容里对每一个search_key进行搜索，对每个search_key同优先级搜索
            for search_key in search_keys:
                rltlist += customedlist.filter(Q(title__icontains=search_key))                
            for search_key in search_keys:
                rltlist += customedlist.filter(Q(content__icontains=search_key))
            # Drop duplicated rec in rltlist
            '''
            for search_key in search_keys:
                rltlist += customedlist.filter(Q(title__icontains=search_key) | Q(content__icontains=search_key))

        elif len(search_keys) == 0:
            sort = "-createdate"
            rltlist += customedlist.order_by(sort)

        totalquerylist = converToDictList(rltlist)
        #print len(rltlist)
        if len(totalquerylist) >= nseg * searchseglen:
            break
    if nseg == 1:
        bbsdictlist = pickedlist + totalquerylist[0:searchseglen]
    else:
        bbsdictlist = totalquerylist[(nseg-1)*searchseglen : nseg*searchseglen]
    if len(bbsdictlist) == 0:
        print "bbs::readDBpagebylastupdatedate: [info] DB is read out!"
        raise NoMoreDBtoRead
    else:
        return bbsdictlist

def getbbsGroupSeg_byLastupdatedatefromDB(group, lastupdatedate):
        bbs_dict_list = []   
        readlist = readDBpagebylastupdatedate(group, lastupdatedate)
        bbsdictlist = converToDictList(readlist)
        return 1, group, None, -1, bbsdictlist
def getbbsGroupSeg_fromDB(nseg, group):
        bbs_dict_list = []   
        '''读一页DB PAGESIZE大小'''
        readlist = readDBbypage(nseg, group)
        bbsdictlist = converToDictList(bbslist)
        return 1, group, None, -1, bbsdictlist

def readDBpagebylastupdatedate(group, lastupdatedate):
    #lastupdatedate:#2019-05-04 15:56:23.484000 00:00
    print "readDBpagebylastupdatedate:lastupdatedate=" + lastupdatedate
    #dt = datetime.strptime('2018-03-02 17:41:20', '%Y-%m-%d %H:%M:%S')        
    dt = datetime.datetime.strptime(lastupdatedate[0:26], '%Y-%m-%d %H:%M:%S.%f')
    readlist = BBS.objects.all().filter(groupid=group,lastupdatedate__lt=dt).order_by('-lastupdatedate')[0:seglen]
    if len(readlist) == 0:
        print "bbs::readDBpagebylastupdatedate: [info] DB is read out!"
        raise NoMoreDBtoRead
    return readlist
'''
 读数据库的第nseg页, nseg >= 1
'''
def readDBbypage(nseg, group):
    readlist = BBS.objects.all().filter(groupid=group).order_by('-lastupdatedate')[seglen*(nseg-1):seglen*nseg]
    if len(readlist) == 0:
        print "bbs::readDBbypage: [info] DB is read out!"
        raise NoMoreDBtoRead
    return readlist

'''
getbbsGroupSeg1_v2
从数据库读第一次数据，整页大小地往后读取，直到读到的数据里出现markcacheid（cache里没有被更新的记录）
'''
def getbbsGroupSeg1_v2(group):
    '''
    每次开始刷新第一页，计数器加1，刷新返回前，要将计数器减1
    '''
    if cache.bbsCache.caches[group].mutex_nRefresh.acquire():
        cache.bbsCache.caches[group].nRefresh += 1
        cache.bbsCache.caches[group].mutex_nRefresh.release()
    readlist = []
    '''刷新操作
    刷新返回的cachetime是执行时的cachetime，不是刷新操作后的新的cachetime
    '''
    '''没有更新，新增记录时，第一次读数据直接读缓存'''
    traceinfo = cache.bbsCache.getLatestTraceinfo(group)
    if len(traceinfo['newpost_ids']) == 0 and len(traceinfo['update_ids']) == 0:
        cachetime = str(cache.bbsCache.caches[group].cachetime)
        status_code, group, cachetime, next_cachestart, bbs_dict_list = getbbsGroupSeg_throughCache(cachetime, 0, group, "-lastupdatedate")
        ret_cachetime = str(cache.bbsCache.caches[group].cachetime)
        if cache.bbsCache.caches[group].mutex_nRefresh.acquire():
            cache.bbsCache.caches[group].nRefresh -= 1
            cache.bbsCache.caches[group].mutex_nRefresh.release()
        if next_cachestart == -1:
            return status_code, group, ret_cachetime, -1, bbs_dict_list
        else:
            return status_code, group, ret_cachetime, seglen, bbs_dict_list
    markcacheid = cache.bbsCache.getfirstNonupdateCacheRec(group)
    print "readbbsGroupSeg1_v2::markcacheid=" + str(markcacheid)
    if markcacheid == -1:
        '''
        此情况为极端情况，即缓存里的所有记录都被更新过。
        '''
        print "bbs::readbbsGroupSeg1:[Warning] All Cached data of group " + str(group) + " are deprecated, server needs to update cache"
        i = 0
        readlist = []
        isSeg1End = False
        while isSeg1End == False:
            print "bbs::readbbsGroupSeg1: read one page in db"
            '''读一页DB PAGESIZE大小'''
            try:
                readpage = readDBbypage(i+1, group)
            except NoMoreDBtoRead:
                bbs_dict_list = []
                bbs_dict_list = converToDictList(readlist)
                ret_cachetime = str(cache.bbsCache.caches[group].cachetime)
                if cache.bbsCache.caches[group].mutex_nRefresh.acquire():
                    cache.bbsCache.caches[group].nRefresh -= 1
                    cache.bbsCache.caches[group].mutex_nRefresh.release()
                return 1, group, ret_cachetime, 0, bbs_dict_list
            i += 1
            for idx in range(len(readpage)):
                _id = readpage[idx].id
                #在非新增的记录里查找第一个没有更新的记录
                if _id not in traceinfo['update_ids'] and _id not in traceinfo['newpost_ids']:
                    isSeg1End = True
                    readpage = readpage[:idx + 1]                        
            readlist += readpage
        bbs_dict_list = []
        bbs_dict_list = converToDictList(readlist)
        ret_cachetime = str(cache.bbsCache.caches[group].cachetime)
        if cache.bbsCache.caches[group].mutex_nRefresh.acquire():
            cache.bbsCache.caches[group].nRefresh -= 1
            cache.bbsCache.caches[group].mutex_nRefresh.release()
        return 1, group, ret_cachetime, 0, bbs_dict_list
        
    else:
        i = 0
        while True:
            print "bbs::readbbsGroupSeg1: read one page in db"
            '''读一页DB PAGESIZE大小'''
            readlist += readDBbypage(i+1, group)
            bbsids = [bbs.id for bbs in readlist]
            i += 1
            if markcacheid in bbsids:
                break
        bbs_dict_list = []
        bbs_dict_list = converToDictList(readlist)
        print "bbs::readbbsGroupSeg1_v2:get " + str(len(readlist)) + " record from DB."
        ret_cachetime = str(cache.bbsCache.caches[group].cachetime)
        if cache.bbsCache.caches[group].mutex_nRefresh.acquire():
            cache.bbsCache.caches[group].nRefresh -= 1
            cache.bbsCache.caches[group].mutex_nRefresh.release()
        return 1, group, ret_cachetime, 0, bbs_dict_list

def getbbsGroupSeg1_withMutex_v2(group):
        readlist = []
        '''cache更新的互斥检测'''
        if cache.bbsCache.caches[group].isupdating == True:
            print "cache::getbbsGroupSeg1_withMutex_v2:Mutex while 1..."
            logging.info("cache::getbbsGroupSeg1_withMutex_v2:Mutex while 1...")
        while cache.bbsCache.caches[group].isupdating == True:
            pass
        if cache.bbsCache.caches[group].isupdating == False:  
            return getbbsGroupSeg1_v2(group)
        else: #cache.bbsCache.caches[group].isupdating == True
            while cache.bbsCache.caches[group].isupdating == True:
                logging.info("cache::getbbsGroupSeg1_withMutex_v2:Mutex while 2...")
                print "cache::getbbsGroupSeg1_withMutex_v2:Mutex while 2..."
            return getbbsGroupSeg1_v2(group)
'''
dbseg1: DB里面读的seg1数据，最后一段与cache可能有重合
此函数去掉没有更新和新增的数据
'''
def filterAllUpdatesAndNewPosts(group, dbseg1):
    epos = 0
    '''屏蔽
    traceinfo = cache.bbsCache.getLatestTraceinfo(group)
    '''
    print dbseg1
    print traceinfo['update_ids']
    print traceinfo['newpost_ids']
    for epos in range(len(dbseg1)):
        print epos
        _id = dbseg1[epos]
        print _id
        '''屏蔽
        isupdate = cache.bbsCache.hasid_in_new_update_ids_v2(group, _id)
        '''
        isnew = _id in traceinfo['newpost_ids']
        if isupdate == False and isnew == False:
            return dbseg1[:epos]
    return dbseg1

def getview_groupid_bbs_permission_name(groupid):
    return "view_group_" + str(groupid) + "_bbs"

def ispublicGroup(groupid):
    group = Group.objects.filter(id=groupid).get()
    ispublic = bool(1 - group.isprivate) #bool取反
    return ispublic

'''
isable_viewdetail
用户是否能够查看帖子内容。
返回True, False
'''
def isable_viewdetail(req, id):
    username = req.user.username
    article = BBS_TABS['SICHUAN'].objects.filter(id=id).get()
    authorname = User.objects.filter(id=article.author_id).get().username
    groupid = article.groupid
    '''公开组返回True'''
    if ispublicGroup(groupid):
        return True
    elif req.user.is_authenticated(): 
        '''用户在该私有组，返回True'''
        mygroups = User.objects.get(username=username).groups.values('id')
        mygroupids = [group['id'] for group in mygroups]
        requser = User.objects.filter(username=username).get()
        usergroups = [group['id'] for group in requser.groups.values('id')]
        #print usergroups
        if groupid in usergroups:
            return True
        #'''用户不在该私有组,友邻组返回True，否则返回False'''
        else:
            friendgroups = PrivateGroupConfig.objects.filter(groupid=groupid).values('viewableTo')
            friendgroupids = [friendgroup['viewableTo'] for friendgroup in friendgroups]
            if len(set(mygroupids) & set(friendgroupids)) > 0:
                return True
            else:
                return False
    else: #未登录
        return False
            


'''
pre_viewdetail
返回 isable(bool), isquestion(bool)
'''
def pre_viewdetail(req, id):
        isable = isable_viewdetail(req, id)
        isquestion = False
        bbsinstance = BBS.objects.filter(id=id).get()
        if bbsinstance.question_issolved is None:  # null in database
            isquestion = False
        else:
            isquestion = True
        return isable, isquestion
'''
getarticledetail
    支持登陆和未登陆访问
    question_issolved字段如果非空，返回里包含'question_issolved', question_answerid

'''
#@login_required
def getarticledetail(req, id):
    Method = req.method
    if Method == 'GET':
        #id = req.GET('id')
        userid = None    #未登陆用户，则把userid置为None
        ihasvoted = False
        print "req.user.username=" + req.user.username
        if req.user.username != "":
            userid = User.objects.get(username=req.user.username).id
        article = BBS_TABS['SICHUAN'].objects.filter(id=id).get()
        authorname = User.objects.filter(id=article.author_id).get().username
        print "getarticledetail"
        print isable_viewdetail(req, id)
        if not isable_viewdetail(req, id):
            print "no permission"
            resp = {}
            resp['status_code'] = -1
            resp['Msg'] = 'no permission'
            response = JsonResponse(resp, content_type="application/json")
            return response
        resp = {}
        resp['status_code'] = 0
        detail = {}
        detail['title'] = article.title
        detail['content'] = article.content
        detail['author'] = authorname
        detail['createdate'] = str(article.createdate)[:19]
        if article.storydate is None:
            detail['storydate'] = ""
        else:
            detail['storydate'] = str(article.storydate)[:19]
        detail['storyampm'] = article.storyampm
        if req.user.is_authenticated:
            detail['hasDianzaned'] = hasUserDianzan(req.user.username, id)
        title_modified_dates = str(article.title_modified_dates)
        print "title_modified_dates:" + title_modified_dates
        if title_modified_dates in ['null', 'None']:
            detail['title_modified_dates'] = []
        else:
            detail['title_modified_dates'] = title_modified_dates.split('#')
            detail['title_modified_dates'] = [date[:19] for date in detail['title_modified_dates']] #只保留精度到时分秒
        content_modified_dates = str(article.content_modified_dates)
        print "content_modified_dates:" + content_modified_dates
        if content_modified_dates in ['null', 'None']:
            detail['content_modified_dates'] = []
        else:
            detail['content_modified_dates'] = content_modified_dates.split('#')            
            detail['content_modified_dates'] = [date[:19] for date in detail['content_modified_dates']] #只保留精度到时分秒
        detail['lastupdatedate'] = str(article.lastupdatedate)
        detail['viewcount'] = article.viewcount
        detail['dianzancount'] = article.dianzancount
        detail['vote_options'] = article.vote_options
        print detail['vote_options']
        detail['vote_rlt'] = article.vote_rlt
        detail['ihasvoted'] = ihasvoted
        if detail['vote_options'] is not None:
            if userid is not None:
                ihasvoted = get_user_vote_optionid(id, userid) >= 0
                detail['ihasvoted'] = ihasvoted
        imgids = [img['id'] for img in article.images.all().values('id')]
        from Image.views import getImgURI as getImgURI
        #detail['images'] = getSortedImages(imgids)
        detail['images'] = [ {'imgid':img['id'], 'path':getImgPath(img['id'], img['userid'],img['imgfilename'])} 
                            for img in article.images.all().values('id', 'userid', 'imgfilename')]
        print detail['images']
        '''提问的帖子'''
        if article.question_issolved is not None:
            detail['question_issolved'] = article.question_issolved
            detail['question_answerid'] = article.question_answerid
        resp['info'] = detail
        response = JsonResponse(resp, content_type="application/json")
        response["Access-Control-Allow-Origin"] = "*" 
        response["Access-Control-Allow-Methods"] = "POST, GET, OPTIONS"
        response["Access-Control-Max-Age"] = "1000"
        response["Access-Control-Allow-Headers"] = "*"
        inc_viewcount(id)
        return response    

'''
getSortedImages
输入完整的图片序列id，输出按序排列的图片信息
return [{'imgid':id, 'path':'imgpath'},...]
'''
def getSortedImages(imgids):
    if len(imgids) == 0:
        return []
    imgs = {}
    print imgids
    imgid_head = -1
    for imgid in imgids:
        image = Image.objects.get(id=imgid)
        imginfo = {}
        imginfo['imgid'] = image.id
        imginfo['path'] = getImgPath(image.id, image.userid, image.imgfilename)
        imginfo['next'] = image.next
        imgs[imgid] = imginfo
        if image.pre == -1:
            imgid_head = image.id
    sortedimgs = [imgs[imgid_head]]
    imgid_next = sortedimgs[-1]['next']
    while imgid_next != -1:
        sortedimgs.append(imgs[imgid_next])
        imgid_next = sortedimgs[-1]['next']
    return sortedimgs

def hasUserDianzan(username, bbsid):
    dianzanusers = BBS.objects.get(id=bbsid).dianzan.all().values()
    for dianzanuser in dianzanusers:
        if dianzanuser['username'] == username:
            return True

    return False

def inc_viewcount(id):
    article = BBS.objects.filter(id=id).get()
    viewcount = article.viewcount
    print "inc_viewcount::viewcount:"
    print article.viewcount
    article.viewcount = viewcount + 1
    article.save()
'''
vote
 userid: id of the user who votes
'''
def vote(bbsid, optionid, user_id):
    print "vote........................."
    print bbsid
    print optionid
    print user_id
    bbs = BBS.objects.filter(id=bbsid)
    if len(bbs) == 0:
        resp = {}
        resp['status_code'] = -1
        resp['msg'] = 'invalid bbsid'
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        return response 
    vote_members = bbs.get().vote_members
    if not is_user_in_vote_members(user_id, json.loads(vote_members)):
        print "vote11111111111111111111"
        resp = {}
        resp['status_code'] = -3
        resp['msg'] = 'this user is not in vote group'
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        return response
    '''
    check if the voting user has voted
    '''
    resp = {}
    if get_user_vote_optionid(bbsid, user_id) >= 0:
        resp = {}
        resp['status_code'] = -2
        resp['msg'] = 'this user has already voted'
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        return response
    else:
        bbs = BBS.objects.get(id=bbsid)
        groupid = bbs.groupid
        vote_options_list = bbs.vote_options.split('#')
        if optionid >= len(vote_options_list) or optionid < 0:
            resp['status_code'] = -1
            resp['msg'] = 'invalid optionid'
            response = HttpResponse(json.dumps(resp), content_type="application/json")
            return response
        option_str = vote_options_list[optionid]
        vote_rlt_json = json.loads(bbs.vote_rlt)
        if vote_rlt_json.has_key(option_str):
            vote_rlt_json[option_str].append(user_id)
        else:
            vote_rlt_json[option_str] = [user_id]
        bbs.vote_rlt = json.dumps(vote_rlt_json)
        bbs.lastupdatedate = str(datetime.datetime.now())
        username = User.objects.filter(id=user_id).get().username
        bbs.lastupdateuser = username
        bbs.save()
        '''屏蔽
        按最后更新时间排序的cache数据跟踪
        group = str(groupid)
        bbsid = bbs.id
        cache.bbsCache.updateupdateTraceinfo(group, bbsid)
        '''
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = '投票成功'
        resp['optionid'] = optionid
        response = HttpResponse(json.dumps(resp), content_type="application/json")
        return response



def clear_vote(bbsid):
    bbs = BBS.objects.get(id=bbsid)
    bbs.vote_rlt = "{}"
    bbs.save()
    resp = {}
    resp['status_code'] = 0
    resp['msg'] = 'Clear Vote successfully'
    response = HttpResponse(json.dumps(resp), content_type="application/json")
    return response
'''
get_user_vote_optionid
  return index of options the the user_id has voted
  return -1 if the user_id has not voted
'''
def get_user_vote_optionid(bbsid, user_id):
    idx = 0
    bbs = BBS.objects.get(id=bbsid)
    vote_options_list = bbs.vote_options.split('#')
    vote_rlt_str = bbs.vote_rlt
    vote_rlt_json = json.loads(vote_rlt_str)    
    for option in vote_options_list:
        if vote_rlt_json.has_key(option):
            users = vote_rlt_json[option]
            if user_id in users:
                return idx
        idx += 1
    if idx >= len(vote_options_list):
        return -1
        
# 图片上传函数
def uploadImg(req): 
    if req.method == 'POST':
        img = Img(img_url=request.FILES.get('img'), text=req.POST)
        img.save()
