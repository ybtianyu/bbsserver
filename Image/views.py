# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import datetime

from django.shortcuts import render
from django.http import HttpResponseRedirect,HttpResponse
import json
from BBS.models import BBS
from models import tmpeditdir as tmpeditdir
from Users.models import User
from Image.models import Image
from ReferedPersons.models import ReferredPersons
from ReferedPersons.fun import getGroupReferredobjects as ReferedPersons_getGroupReferredobjects
from Image.models import makeImgpath
import os
from osUtils import mvfile

# Create your views here.
#from Image.models import imgdir as imgdir

def getImgPath(imgid, userid, imgfilename):
    imgpath = str(Image.objects.get(id=imgid).img)
    return imgpath

def getImgURI(imgid, userid, imgfilename):
    imgpath = str(Image.objects.get(id=imgid).img)
    return imgpath

def uploadbbsImage(req):
    print ("uploadbbsImage...")
    print req.POST
    img = req.FILES['imgfile']
    print str(img) + " Note:it's original filename " 
    #pre = int(req.POST['pre_imgid'])
    #next = int(req.POST['next_imgid'])
    filename = img.name
    username = req.user.username
    user_id = User.objects.get(username=username).id
    try:
        bbsid = -1
        imgid, path = createbbsImage(filename, img, user_id, bbsid)
        print "Image object has been updated"
        #if str(img) != path:
        #    print "uploaded filename has been modified"
        print "path=" + path
        #print str(img) + " Note: it's still displayed with original filename" 
        #print str(Image.objects.get(id=imgid).img)
        image = Image.objects.get(id=imgid)
        #image.img = path
        #image.filename = os.path.basename(path)
        #image.save()
        resp = {}
        resp['status_code'] = 0
        resp['imgid'] = imgid
        resp['path'] = path
        resp['msg'] = 'image is uploaded successfully.'
        print resp
        print str(Image.objects.get(id=imgid).img)
        return HttpResponse(json.dumps(resp), content_type="application/json")
    except ImageSortError:
        resp = {}
        resp['status_code'] = -2
        resp['imgid'] = -1
        resp['msg'] = 'image is uploaded successfully, but image sort failed.'
        return HttpResponse(json.dumps(resp), content_type="application/json")
    except Exception:
        resp = {}
        resp['status_code'] = -1
        resp['imgid'] = -1
        resp['msg'] = 'image upload failed.'
        print 'image upload failed.'
        return HttpResponse(json.dumps(resp), content_type="application/json")

def deletebbsImages(req):
    if req.user.is_authenticated():
        imgids = req.POST['imgids']
        imgid_list = []
        if len(imgids) > 0:
            imgidstr_list = imgids.split('#')
            imgid_list = [int(idstr) for idstr in imgidstr_list]
        try:
                userid = User.objects.get(username=req.user.username).id
                fun_deletebbsImages(userid, imgid_list)
                resp = {}
                resp['status_code'] = 0
                resp['msg'] = 'images are deleted successfully.'
                return HttpResponse(json.dumps(resp), content_type="application/json")
        except Exception, e:
                print e
                resp = {}
                resp['status_code'] = -1
                resp['msg'] = 'images delete failed.'
                return HttpResponse(json.dumps(resp), content_type="application/json")    

class ImageSortError(Exception):
    pass

#pre=-1, next=-1表示数据库里不对图像进行排序
def createbbsImage(filename, img, user_id, bbsid=-1, pre=-1, next=-1):
        imgid = -1
        print "Image::createbbsImage"
        image = Image.objects.create(imgfilename=filename, img=img, userid=user_id, 
                                date=datetime.datetime.now(),
                                bbsid=-1, groupid=-1,
                                pre=pre, next=next)
        print "1111111"
        print filename 
        print "isfile"
        print os.getcwd() + os.path.sep + str(image.img)
        print os.path.isfile(os.getcwd() + os.path.sep + str(image.img))
        print "222222"
        imgid = image.id
        image.pre = pre
        image.next = next
        path = str(image.img)
        print "imgid=" 
        print imgid
        '''2023.6.15'''
        if filename != os.path.basename(path):
            print "uploaded filename has been modified"
            image.imgfilename = os.path.basename(path)
        try:
                if pre != -1:
                        preimg = Image.objects.get(id=pre)
                        preimg.next = imgid                        
                        preimg.save()
                if next != -1:
                        nextimg = Image.objects.get(id=next)                        
                        nextimg.pre = image.id
                        nextimg.save()
                image.save()
        except Exception, e:
                print e
                raise ImageSortError
        print "Image::createbbsImage: Normal return"
        return imgid, path

'''
updateImagePathAndImagedateField
更新图片的存放路径和date字段
'''
def updateImagePathAndImagedateField(imgdb, date, userid):
        original_path = str(imgdb.img)
        to_path = makeImgpath(userid, date, imgdb.imgfilename)
        to_path_dir = os.path.split(to_path)[0]
        print "move file: " + original_path + '==>' + to_path_dir
        brenamefile, filename, status = mvfile(original_path, to_path_dir)
        if status == 0:
            if brenamefile == 1:
                to_path = makeImgpath(userid, date, filename)
                imgdb.date = date
                imgdb.img = to_path
                imgdb.imgfilename = filename
                imgdb.save()
            else:
                imgdb.date = date
                imgdb.img = to_path
                imgdb.save()
        else:
            print "[Warning]:Failed to execute updateImagePathAndImagedateField for imgid " + str(imgdb.id)
        return status


def fun_deletebbsImages(userid, imgid_list):
        for imgid in imgid_list:
                print "imgid=" + str(imgid)
                imgpath = getImgPath(imgid, userid, Image.objects.get(id=imgid).imgfilename)
                print "imgpath=" + imgpath +"###"
                Image.objects.filter(id=imgid).delete()                
                os.remove(imgpath)
   
def sortImages(req):
    print "sortImages....."
    imgids = req.POST['imgids'].split('#')
    print imgids
    try:
        for i in range(len(imgids) - 1):
                print "i=" + str(i)
                img1 = Image.objects.get(id=imgids[i])
                img2 = Image.objects.get(id=imgids[i+1])
                img1.next = img2.id
                img1pre = -1
                if i > 0:
                    img1pre = imgids[i-1]
                img1.pre = img1pre
                img1.save()
        rearimgpre = -1
        if len(imgids)>1:
                rearimgpre = imgids[len(imgids)-2]
        else:
                rearimgpre = -1
        rearimg = Image.objects.get(id=imgids[len(imgids)-1])
        rearimg.pre = rearimgpre
        rearimg.next = -1
        rearimg.save()
        resp = {}
        resp['status_code'] = 0
        resp['msg'] = 'images are sorted successfully.'
        return HttpResponse(json.dumps(resp), content_type="application/json")    
    except Exception, e:
        print e
        resp = {}
        resp['status_code'] = -1
        resp['msg'] = 'sort images failed.'
        return HttpResponse(json.dumps(resp), content_type="application/json")    
           
''' 搜索图像 start'''
def getImages(req):
        startpos = int(req.GET['startpos'])
        postdatebegin = req.GET['postdatebegin_key']
        postdateend = req.GET['postdateend_key']
        if postdateend != "":
                postdateend += " 23:59:59.000000"
        groups = req.GET['groups']
        grouplist = [int(groupid) for groupid in groups.split('#')]
        paramfilterRo = None 
        RoLogic = -1
        try:
                paramfilterRo = json.loads(req.GET['filterRo'])
                RoLogic = int(req.GET['RoLogic'])
        except Exception,e:
                pass
        filterRo = parsefilterRo(paramfilterRo)
        seglen = 10
        bbs_images = {}
        '''图片记录放到imgs列表'''
        sort = "-date"
        imgs = Image.objects.all().filter(groupid__in=grouplist)
        if postdateend != "":
                imgs = imgs.filter(date__lte=postdateend)
        if postdatebegin != "":
                imgs = imgs.filter(date__gte=postdatebegin)
        imgs = imgs.order_by(sort)
        print "imgs len=" + str(len(imgs))
        if startpos >= len(imgs):
                resp = {}
                resp['status_code'] = -1
                resp['error_code'] = 2
                resp['bbs_images_list'] = []
                resp['msg'] = 'no more data.'
                return HttpResponse(json.dumps(resp), content_type="application/json") 
        else:
                checkimgs = imgs[startpos:]
                bbs_images_list, imgcnt = makebbs_images_list(checkimgs, filterRo, RoLogic)
                startpos += imgcnt
                if len(bbs_images_list) > 0:
                        resp = {}
                        resp['status_code'] = 0
                        resp['bbs_images_list'] = bbs_images_list
                        resp['startpos'] = startpos
                        return HttpResponse(json.dumps(resp), content_type="application/json") 
                else:
                        resp = {}
                        resp['status_code'] = -1
                        resp['error_code'] = 2
                        resp['bbs_images_list'] = []
                        resp['msg'] = 'no more data.'
                        return HttpResponse(json.dumps(resp), content_type="application/json") 

def makebbs_images_list(imgs, filterRo, RoLogic):
                bbsidseqkey = []
                bbs_images = {}
                imgcnt = 0
                seglen = 10
                for img in imgs:
                        groupid = img.groupid
                        if isfilterGroup(groupid, filterRo) and meetFilterCondition(img, filterRo, RoLogic) == False:
                                imgcnt += 1
                                continue
                        bbsid = img.bbsid
                        imgid = img.id
                        date = str(img.date) #图片时间与bbs帖子发布时间相同
                        path = str(img.img)                        
                        if bbs_images.has_key(str(bbsid)) == False:
                                #print "+++" + str(bbsid)
                                if len(bbs_images.keys()) >= seglen:
                                        break
                                else:
                                        bbsidseqkey.append(str(bbsid))
                                        title = BBS.objects.get(id=bbsid).title
                                        bbs_images[str(bbsid)] = {
                                                'title':title,
                                                'date':date[:10],
                                                'groupid':groupid,
                                                'imgs':[{
                                                        'imgid':imgid,
                                                        'path':path
                                                }]
                                        }
                                        imgcnt += 1
                        else:
                                #print bbsid
                                bbs_images[str(bbsid)]['imgs'].append({
                                                'imgid':imgid,
                                                'path':path
                                        })
                                imgcnt += 1                 
                        
                '''字典转换为列表'''
                bbs_images_list = []
                for bbsid_str in bbsidseqkey:
                        #print "bbsid_str=" + bbsid_str
                        bbs_images_list.append({
                                'bbsid':int(bbsid_str),
                                'title':bbs_images[bbsid_str]['title'],
                                'date':bbs_images[bbsid_str]['date'],
                                'groupid':bbs_images[bbsid_str]['groupid'],
                                'imgs':bbs_images[bbsid_str]['imgs']
                        })
                return bbs_images_list, imgcnt


def parsefilterRo(paramfilterRo):
        if paramfilterRo is None:
                return None
        filterRodict = {}
        for groupidstr in paramfilterRo.keys():
                ros = paramfilterRo[groupidstr]
                filterroids = [ro['roid'] for ro in ros]
                filterRodict[groupidstr] = filterroids
        return filterRodict

def isfilterGroup(groupid, filterRo):
        #print "isfilter" + str(groupid)
        #print filterRo
        if filterRo is not None and filterRo.has_key(str(groupid)):
                if len(filterRo[str(groupid)]) == 1 and filterRo[str(groupid)][0] == -1:
                        #print "False"
                        return False
                else:
                        #print "True"
                        return True
        else:
                #print "False"
                return False

def meetFilterCondition(imgdb, filterRo, RoLogic):
        #print "imgid=" + str(imgdb.id)
        groupid = imgdb.groupid
        ros = filterRo[str(groupid)]
        filterroidsset = set(ros)
        imgRoidsvalue = imgdb.ros.all().values('id')
        imgRoidsset = set([v['id'] for v in imgRoidsvalue])
        #print filterroidsset
        #print imgRoidsset
        if RoLogic == 1:  #逻辑或
                if len(filterroidsset & imgRoidsset) > 0:
                        return True
                else: return False
        elif RoLogic == 2:  #逻辑与
                meet = True
                for froid in set(filterroidsset):
                        if froid not in  imgRoidsset:
                                meet = False
                                return meet
                return meet
        else: return True

''' 搜索图像 end'''

def getreferredobjects(req):
        if req.method != 'GET':
                return
        imgid = int(req.GET['imgid'])
        print imgid
        roids = []
        imgdb = Image.objects.get(id=imgid)
        groupid = imgdb.groupid
        
        rosdb = imgdb.ros.all()
        for rodb in rosdb:
                print "rodb.id=" + str(rodb.id)
                roids.append(rodb.id)
        
        gros = ReferedPersons_getGroupReferredobjects(groupid)
        resp = {}
        resp['status_code'] = 0
        resp['roids'] = roids
        resp['groids'] = gros
        return HttpResponse(json.dumps(resp), content_type="application/json") 

'''
modifyreferredobjects
设置图像的Ro是否勾选
imgid
setroids: 勾选操作的Ro id
unsetroids: 去掉勾选操作的Ro id
'''
def modifyreferredobjects(req):
        if req.method != 'POST':
                return
        imgid = req.POST['imgid']
        setroids = req.POST['setroids']
        unsetroids = req.POST['unsetroids']
        imgdb = Image.objects.get(id=imgid)
        print setroids
        if setroids == "":
                setroidlist = []
        else:
                setroidlist = setroids.split('#')
        if unsetroids == "":
                unsetroidlist = []
        else:
                unsetroidlist = unsetroids.split('#')
        print "setroidlist="
        print setroidlist
        print "unsetroidlist="
        print unsetroidlist
        #if isUserGroupMember:
        try:
                for roid in setroidlist:
                        imgdb.ros.add(ReferredPersons.objects.get(id=roid))
                for roid in unsetroidlist:
                        imgdb.ros.remove(ReferredPersons.objects.get(id=roid))
                resp = {}
                resp['status_code'] = 0
                return HttpResponse(json.dumps(resp), content_type="application/json") 
        except Exception, e:
                resp = {}
                resp['status_code'] = -1
                return HttpResponse(json.dumps(resp), content_type="application/json") 
        
