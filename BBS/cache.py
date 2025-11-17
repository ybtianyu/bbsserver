# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from django.shortcuts import render
from django import forms
import datetime
import math
from django.utils.timezone import utc
import json
import django.core.serializers
from django.http import HttpResponseRedirect,HttpResponse, JsonResponse
from django.contrib.auth.models import Permission
from Users.models import User
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth.decorators import login_required
from BBS.models import BBS
from Group.models import Group
from BBS.models import is_user_in_vote_members
import bbs
import threading
from threading import Thread, local

import logging  
logging.basicConfig(level=logging.DEBUG,  
                    format='%(asctime)s %(filename)s[line:%(lineno)d] %(levelname)s %(message)s',  
                    datefmt='%a, %d %b %Y %H:%M:%S',  
                    filename='test.log',  
                    filemode='w')
def Singleton(cls):
    _instance = {}

    def _singleton(*args, **kargs):
        if cls not in _instance:
            _instance[cls] = cls(*args, **kargs)
        return _instance[cls]

    return _singleton
class CacheDroppedRequested(Exception):  #cache在请求时已被更新，请求的cache不可用
    pass
class UpdatingCacheCofflict(Exception):
    pass

@Singleton
class BBSCache:
    class Cache:
        def __init__(self):
            self._cache = None
            self.cachetime = ""
            self.hascache = False
            self.cachesize = 0
            self.isupdating = False
            self.mutex_nreadingProcess = threading.Lock()
            self.nreadingProcess = 0 #读cache计数器，当前正在读该缓存的任务数
            self.mutex_nRefresh = threading.Lock()
            self.nRefresh = 0
            self.mutex_nSync = threading.Lock()
            self.nSync = 0
            self.mutex_nNewPostUpdates = threading.Lock()
            self.nNewPostUpdates = 0

    def __init__(self):
        print "self.__init__"
        # Dict of Cache object, key is groupid
        self.caches= {} 
        self.testupdateLimit = 50
        self.seglen = 10
        self.nCachePages = 50
        self.MAXCACHESIZE = self.seglen * self.nCachePages
        self.updateIntervalSeconds = 3660
        self.ordered_cachetimes_groups = {}
        self.trace_groups = {}

    #@staticmethod
    def addTraceGroup(self, group):  
        self.ordered_cachetimes_groups[group] = []
        self.trace_groups[group] = {}
    
    #@staticmethod
    def createBlankTraceinfo(self, group, cache):
        cachetime = cache.cachetime
        cachesize = cache.cachesize
        self.ordered_cachetimes_groups[group].append(cachetime)
        self.trace_groups[group][cachetime] = {'cachesize':cachesize, 'newpost_ids':[], 'update_ids':[]}
        #print "cache::createBlankTraceinfo:len of ordered_cachetimes_groups["+group+"]=" + str(len(self.ordered_cachetimes_groups[group]))
    '''
    getLatestTraceinfo
      获取cache的traceinfo
    '''
    #@staticmethod
    def getLatestTraceinfo(self, group):
        size = len(self.ordered_cachetimes_groups[group])
        latest_cachetime = self.ordered_cachetimes_groups[group][size - 1]
        return self.trace_groups[group][latest_cachetime]

    '''
    updateupdateTraceinfo
      当前cache的traceinfo里添加bbs记录的更新记录。更新记录包括bbsid,以及该记录在cache里的索引
      update_ids里只添加非新增的记录的更新。cache更新后新增的记录如果被更新，不添加到traceinfo['update_ids']里
      如果该bbsid在之前已被更新添加过，则不修改traceinfo
    '''
    #@staticmethod
    def updateupdateTraceinfo(self, group, bbsid):
        cacheidx = self.containsid(group, bbsid)
        if self.hasid_in_new_post_ids_v2(group, bbsid) == False:
            if self.hasid_in_new_update_ids_v2(group, bbsid) == False:
                self.getLatestTraceinfo(group)['update_ids'].append({'id':bbsid, 'cacheidx':cacheidx})

    #@staticmethod
    def updatenewpostTraceinfo(self, group, bbsid):
        self.getLatestTraceinfo(group)['newpost_ids'].append(bbsid)
    
    '''
    hasid_in_new_update_ids_v2
    正在使用的cache从生成起后，更新的记录里面查找参数id
    查找到返回True，没查找到返回False
    '''
    #@staticmethod
    def hasid_in_new_update_ids_v2(self, group, id):
        traceinfo = self.getLatestTraceinfo(group)
        for i in range(len(traceinfo['update_ids'])):
            if traceinfo['update_ids'][i]['id'] == id:
                return True
        return False

    #@staticmethod
    def hasid_in_new_post_ids_v2(self, group, id):
        traceinfo = self.getLatestTraceinfo(group)
        for i in range(len(traceinfo['newpost_ids'])):
            if traceinfo['newpost_ids'][i] == id:
                return True
        return False


    #@staticmethod       
    def hascache(self, group):
        if self.caches.has_key(group) :
            return self.caches[group].hascache and self.caches[group]._cache.count() > 0
        return False


    #@staticmethod
    def initCaches(self):
        groups = [x['id'] for x in Group.objects.all().values('id') ]
        print "Cache:createCache:create caches for groups" 
        print groups
        for groupid in groups: 
            self.initCache(str(groupid))

    #@staticmethod
    def initCache(self, group):
        self.createGroupCache(group)
        self.addTraceGroup(group)
        self.createBlankTraceinfo(group, self.caches[group])
        
    #@staticmethod
    def createGroupCache(self, groupid):
        cache = self.Cache()
        '''
        id, title, lastupdatedate, update_user
        '''
        cache._cache = BBS.objects.filter(groupid=groupid).order_by('-lastupdatedate')[0:self.MAXCACHESIZE]
        '''
        先不用列表
        querylist = []
        for item in queryset:
            rec = new CacheRecord()
            
            querylist.append(item)
        '''        
        ids = [rec.id for rec in cache._cache] #先读一遍
        cache.cachetime = str(datetime.datetime.now())
        cache.hascache = True
        self.caches[groupid] = cache
        cache.cachesize = cache._cache.count()
        #定时更新cache
        timer = threading.Timer(self.updateIntervalSeconds, self.updateCacheTimerfun, (groupid,))  #首次启动
        timer.start()


    #@staticmethod
    def updateCacheTimerfun(self, group):
        self.updateCache(group)
        '''
        if group == "15":
            self.testupdateLimit -= 1
            print self.testupdateLimit
        if self.testupdateLimit >= 0:
            timer = threading.Timer(self.updateIntervalSeconds, self.updateCacheTimerfun, (group,))
            timer.start()
        '''
        timer = threading.Timer(self.updateIntervalSeconds, self.updateCacheTimerfun, (group,))
        timer.start()

    '''
    groupid: str of group id
    '''
    #@staticmethod
    def updateCache(self, groupid):
        logging.info("call cache.updateCache")
        logging.info(threading.currentThread())
        logging.info(str(datetime.datetime.now()))
        cache = self.caches[groupid]
        cache.isupdating = True
        if cache.nreadingProcess > 0 or cache.nNewPostUpdates > 0 or cache.nSync > 0 or cache.nRefresh > 0:
            logging.info("cache::updateCache while loop because other cofflicting process is operating")
        while cache.nreadingProcess > 0 or cache.nNewPostUpdates > 0 or cache.nSync > 0 or cache.nRefresh > 0:
            pass
        '''
        更新cache
        '''
        cache = self.Cache()
        '''
        id, title, lastupdatedate, update_user
        '''
        
        groupid_int = int(groupid)
        cache._cache = BBS.objects.filter(groupid=groupid_int).order_by('-lastupdatedate')[0:self.MAXCACHESIZE]
        ids = [rec.id for rec in cache._cache] #先读一遍 参考https://www.cnblogs.com/JetpropelledSnake/p/9276763.html
        cache.cachetime = str(datetime.datetime.now())
        cache.hascache = True
        cache.cachesize = cache._cache.count()
        self.caches[groupid] = cache
        self.createBlankTraceinfo(groupid, self.caches[groupid])
        
        #import time
        #time.sleep(0.02)

        cache.isupdating = False
        #print str(datetime.datetime.now()) + "updateCache done for group " + groupid
        #logging.info(str(datetime.datetime.now()) + "updateCache done for group " + groupid)
    '''
    读一个组
    '''
    #@staticmethod
    def getbbsGroupSegfromCache(self, cachetime, cachestart, group, sort):
        #print "Cache::getbbsGroupSegfromCache for group " + str(group)
        #print "Cache::getbbsGroupSegfromCache:cachestart=" + str(cachestart)
        cache = self.caches[group]
        print "cache::getbbsGroupSegfromCache:cachetime=" + cachetime
        print "cache::getbbsGroupSegfromCache:cache.cachetime=" + cache.cachetime
        if cachetime == str(cache.cachetime):
            print "time right......."
        if cachetime < str(cache.cachetime):
            raise CacheDroppedRequested
        elif cachetime > str(cache.cachetime):
            print "cache::getbbsGroupSegfromCache: [Warning] error cachetime!"
            pass   
        assert(cache.hascache == True)
        readlist = []
        cachetime = str(cache.cachetime)
        _cache = cache._cache
        #ncacherec = cache.count()
        
        '''cache更新的互斥检测'''
        if self.caches[group].isupdating == True:
            print "cache::getbbsGroupSegfromCache:Mutex while 1..."
            logging.info("cache::getbbsGroupSegfromCache:Mutex while 1...")
        while self.caches[group].isupdating == True:
            pass
        if self.caches[group].isupdating == False:
            pos = local()
            pos.v, readlist = self.readpagefrom_cache(group, cachestart)
        else:
            logging.info("cache::getbbsGroupSegfromCache: updating cache is detected at reading cache.")
            print "cache::getbbsGroupSegfromCache: [info] updating cache is detected at reading cache."
            raise CacheDroppedRequested
        bbs_dict_list = []
        bbs_dict_list = bbs.converToDictList(readlist)
        print "Cache::getbbsGroupSegfromCache:get following bbs id:"
        print [x['id'] for x in bbs_dict_list]
        return 0, group, cachetime, pos.v, bbs_dict_list

    #@staticmethod
    def readpagefrom_cache(self, group, cachestart):
        '''
        每次开始读缓存，缓存读计数器加1，读完后计数器减1
        '''
        if self.caches[group].mutex_nreadingProcess.acquire():
            self.caches[group].nreadingProcess += 1
            self.caches[group].mutex_nreadingProcess.release()
        cache = self.caches[group]
        _cache = cache._cache
        readlist = []
        ncacheread = local()
        pos = local()
        ncacheread.v = 0
        pos.v = cachestart
        while ncacheread.v < self.seglen and pos.v < self.caches[group].cachesize:
            #print "Cache::getbbsGroupSegfromCache:read one cache record"
            _id = _cache[pos.v].id
            if self.hasid_in_new_update_ids_v2(group, _id) == False:
                readlist.append(_cache[pos.v])
                print _cache[pos.v].id
                ncacheread.v += 1
            pos.v += 1
        if self.caches[group].mutex_nreadingProcess.acquire():
            self.caches[group].nreadingProcess -= 1
            self.caches[group].mutex_nreadingProcess.release()
        if pos.v >= self.caches[group].cachesize:
            pos.v = -1
        if pos.v == -1:
            print "cache::getbbsGroupSegfromCache: [info]: Cache is read out!..."
        return pos.v, readlist
    '''
    返回缓存里第一个没有被更新的记录的bbsid
    若缓存里的记录都在该缓存生成后被更新，则返回-1
    根据update_ids跟踪数据判断缓存的记录是否已被更新
    '''
    #@staticmethod
    def getfirstNonupdateCacheRec(self, group):
        if self.hascache(group) == False:
            return -1
        cache = self.caches[group]
        _cache = cache._cache
        traceinfo = self.getLatestTraceinfo(group)
        i=0
        while(i < self.caches[group].cachesize):
            if self.hasid_in_new_update_ids_v2(group, _cache[i].id) == False:
                return _cache[i].id
            else:
                i += 1
                continue
        return -1  

    '''
    containsid
    if id is referred in cache, return index of the id in the cache
    if id is not referred in cache, return -1
    '''
    #@staticmethod
    def containsid(self, group, _id):
        print "containsid:_id="+str(_id)
        cache = self.caches[group]
        for i in range(cache.cachesize):
            if cache._cache[i].id == _id:
                print "containsid:return True"
                return i
        return -1

    #@staticmethod
    def synccache_withMutex(self, group, cachetime, cachestart):
        '''cache更新的互斥检测'''
        if self.caches[group].isupdating == True:
            print "cache::synccache_withMutex:Mutex while 1..."
            logging.info("cache::synccache_withMutex:Mutex while 1...")
        while self.caches[group].isupdating == True:
            pass
        if self.caches[group].isupdating == False:
            logging.info("synccache_withMutex:start synccache")
            return self.synccache(group, cachetime, cachestart)
        else:
            logging.info("synccache_withMutex: raise UpdatingCacheCofflict")
            raise UpdatingCacheCofflict

    #@staticmethod
    def synccache(self, group, cachetime, cachestart):
        '''
        每次开始读缓存，缓存读计数器加1，读完后计数器减1
        '''
        if self.caches[group].mutex_nSync.acquire():
            self.caches[group].nSync += 1
            self.caches[group].mutex_nSync.release()
        new_cachestart = 0
        cachetimeidx = 0
        print "cache::synccache:ordered_cachetimes_groups[group]="
        print self.ordered_cachetimes_groups[group]
        print "cache::synccache:old cachetime=" + cachetime
        '''在ordered_cachetimes_groups查找cachetime的下标'''
        for cachetimeidx in range(len(self.ordered_cachetimes_groups[group])):
            if self.ordered_cachetimes_groups[group][cachetimeidx] == cachetime:
                break
        print "cache::synccache:cachetimeidx=" + str(cachetimeidx)
        print "cache::self.ordered_cachetimes_groups[" + group + "]" 
        assert(cachetimeidx + 1 < len(self.ordered_cachetimes_groups[group]) )
        reqcachetimeidx = cachetimeidx
        while cachetimeidx < len(self.ordered_cachetimes_groups[group]) - 1:
            print "---------------------"
            print "cache::synccache:cachetimeidx=" + str(cachetimeidx)
            cachetime = self.ordered_cachetimes_groups[group][cachetimeidx]
            traceinfo = self.trace_groups[group][cachetime]
            next_cachetime = self.ordered_cachetimes_groups[group][cachetimeidx + 1]
            next_cache_size = self.trace_groups[group][next_cachetime]['cachesize']
            new_cachestart = self.sync_step_cache(cachestart, traceinfo['update_ids'], traceinfo['newpost_ids'], next_cache_size)
            if new_cachestart == -1: #同步后cachestart已超出了cache大小，cache已无效
                newposts = self.getnewpostsSinceCachetime(group, reqcachetimeidx)
                print "cache::synccache:newposts since requested cachetime=" + str(len(newposts))
                if self.caches[group].mutex_nSync.acquire():
                    self.caches[group].nSync -= 1
                    self.caches[group].mutex_nSync.release()
                return self.caches[group].cachetime, -1
            cachetimeidx += 1
            cachestart = new_cachestart #使用新的缓存索引进行下一次迭代
        #此时cachetimeidx == len(self.ordered_cachetimes_groups[group]) - 1
        if self.caches[group].mutex_nSync.acquire():
            self.caches[group].nSync -= 1
            self.caches[group].mutex_nSync.release()
        return self.caches[group].cachetime, new_cachestart

    '''
    sync_step_cache
     历史缓存的某个记录的索引，计算出在经过新增和更新记录后，该记录在该改历史缓存的下一个缓存里的索引
     输入：
     cachestart:历史缓存的某个记录的索引
     updateinfo:使用历史缓存的时候，更新bbs记录的跟踪信息，包含当时的记录在历史缓存里的索引
     newpostinfo:使用历史缓存的时候，新增bbs记录的跟踪信息，包含当时的记录在历史缓存里的索引
     next_cache_size:历史缓存的下一个缓存的大小
    '''
    #@staticmethod
    def sync_step_cache(self, cachestart, updateinfo, newpostinfo, next_cache_size):
        nskip = 0
        nsupass_updates = 0
        for i in range(len(updateinfo)):
            if updateinfo[i]['cacheidx'] == -1 or updateinfo[i]['cacheidx'] >= cachestart:
                nsupass_updates += 1
        nskip += nsupass_updates
        nskip += len(newpostinfo)
        new_cachestart = cachestart + nskip
        print "cache::sync_step_cache:nskip=" + str(nskip)
        print "cache::sync_step_cache:newpostinfo len=" + str(len(newpostinfo))
        print "cache::sync_step_cache:supass_updates len=" + str(nsupass_updates)
        print "cache::sync_step_cache:synchronized cachestart=" + str(new_cachestart)
        if new_cachestart >= next_cache_size:  #cachestart已超出了cache大小，cache已无效
            new_cachestart = -1
            print "cache::sync_step_cache:synchronized cachestart=" + str(new_cachestart)
            return -1       
        return new_cachestart

    '''
    getnewpostsSinceCachetime
    获取从历史缓存到当前缓存之间新增的记录id
    输入：
    cachetimeidx:历史缓存在ordered_cachetimes_groups中的下标
    '''
    #@staticmethod
    def getnewpostsSinceCachetime(self, group, cachetimeidx):
        newposts = []
        while cachetimeidx < len(self.ordered_cachetimes_groups[group]):
            cachetime = self.ordered_cachetimes_groups[group][cachetimeidx]
            newposts += self.trace_groups[group][cachetime]['newpost_ids']
            cachetimeidx += 1
        return newposts

bbsCache = BBSCache()