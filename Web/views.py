# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from django.shortcuts import render, render_to_response
from tinymce.models import HTMLField
from django import forms
#import BBS.bbs as bbs
import BBS.views as bbs
import district.views as district
import Users.views as Users
from Group.views import getUsergroups as getUsergroups
from django.contrib import auth
import json
import shutil
import os
import Image.views as Image_lib
from Image.models import Image
from Users.models import User
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect,HttpResponse
from django.shortcuts import render

edit_dict={}
from Image.models import tmpeditdir as tmpeditdir
# Create your views here.
def webgetarticledetail(req, id): 
    print "Web_views::webgetarticledetail"
    data = bbs.getarticledetail(req, id) #JsonResponse
    json_data = json.loads(data.content)
    #print json.loads(json_data)
    if json_data['status_code'] == 0:
        title = json_data['info']['title']
        content = json_data['info']['content']
        createdate = json_data['info']['createdate']
        viewcount = json_data['info']['viewcount']
        return render_to_response('bbsdetail.html',{'title':title,'content':content,'createdate':createdate,'viewcount':viewcount})

@login_required
def webbbsnewpostedit(req, groupid_str):
    print req.user.username
    print "Web_views::webbbsnewpostedit"
    groupid = groupid_str
    img_url_list = []
    '''
    images_db = Image.objects.all()
    for image in images_db:
      print image.img.url
      img_url_list.append(image.img.url)
    '''
    username = req.user.username
    userid = str(User.objects.filter(username=username).get().id)
    if os.path.isdir(tmpeditdir + userid):
        pass
    else:
        os.mkdir(tmpeditdir + userid)
    for imgfile in os.listdir(tmpeditdir + userid):
        userid = str(User.objects.filter(id=userid).get().id)
        img_url = "../../img/" + userid + os.path.sep + imgfile
        img_url_list.append(img_url)
    content = "<p><span style=\"color: #99cc00;\">Hello, <span style=\"font-size: large;\">World</span>!Hello, World!Hello, World!Hello, World!Hello,World!</span>1234567890123456789012345678901234567890123456789012345678901234567890123456789012345678901234567890</p>";
    params = {'groupid':groupid, 'images_url': img_url_list, 'content':content}
    return render_to_response('bbs-new-post-edit.html', params)
	
class WebPostForm(forms.Form):
    title = forms.CharField(label='标题', max_length=128)
    content = forms.CharField(label='正文')#HTMLField()
    groupid = forms.CharField(label='分组', max_length=128)

def webpostbbs(req):
    print "Web_views::webpostbbs"
    form = WebPostForm(req.POST)
    if form.is_valid():
        print "valid Webform"
        print req.POST
    else:
        print "invalid Webform"
    title = form.cleaned_data['title']
    content = form.cleaned_data['content']
    groupid = form.cleaned_data['groupid']
    username = req.user.username
    print title
    print content
    print username
    content = bbs.postbbs(req).content
    bbsid = json.loads(content)['status_code']
    if bbsid >= 0:
        userid = str(User.objects.filter(username=username).get().id)
        if not edit_dict.has_key(userid):
            return HttpResponseRedirect('/web/index/')
        else:
            print "edit_dict[userid]="
            print edit_dict[userid]
            #更新数据库

            for imgid in edit_dict[userid]['imgid_list']:
                image = Image.objects.get(id=imgid)
                image.bbsid = bbsid
                image.save()
            del_file(tmpeditdir + os.path.sep + userid)
            del edit_dict[userid]
        response = HttpResponseRedirect('/web/index/')
        return response

def webuploadbbsImage(req, groupid):
    print ("Enter webuploadbbsImage...")
    print req.FILES
    print req.POST
    authorname = req.user.username
    print req.is_ajax() #https://docs.djangoproject.com/en/1.11/ref/request-response/
    ##file_content = ContentFile(request.FILES['image'].read())  
    filename = req.FILES['image'].name
    img = req.FILES['image']
    print "authorname="
    print authorname
    user_id = User.objects.filter(username=authorname).get().id
    imgid = Image_lib.createbbsImage(filename, img, user_id, -1, -1, -1)
    if imgid >= 0:
        #更新edit_dict['userid']
        userid=str(user_id)
        imgid_list = []
        content = ""
        if edit_dict.has_key(userid):
            imgid_list = edit_dict[userid]['imgid_list']
            content = edit_dict[userid]['content']
        imgid_list.append(imgid)
        
        edit_dict[userid] = {
                'content':content,
                'imgid_list':imgid_list
        }
        #复制文件
        imgsrc = "img/" + userid + os.path.sep + filename
        imgdst = tmpeditdir + userid + os.path.sep + filename
        shutil.copyfile(imgsrc, imgdst)
        return HttpResponseRedirect('/web/bbsnewpostedit/'+groupid+"/")

def webdeletebbsImages(req, groupid):
    username = req.user.username
    userid = str(User.objects.filter(username=username).get().id)
    if edit_dict.has_key(userid):
        Image_lib.fun_deletebbsImages(userid, edit_dict[userid]['imgid_list'])
        del edit_dict[userid]
    #删除临时目录下的文件
    del_file(tmpeditdir + userid)
    return HttpResponseRedirect('/web/bbsnewpostedit/'+groupid+"/")

def del_file(path):
    if not os.path.isdir(path):
        return
    ls = os.listdir(path)
    for i in ls:
        c_path = os.path.join(path, i)
        if os.path.isdir(c_path):
            del_file(c_path)
        else:
            os.remove(c_path)

class UserForm(forms.Form):
    username = forms.CharField(label='用户名',max_length=100)
    password = forms.CharField(label='密__码',widget=forms.PasswordInput())
'''
import sys
sys.path.append('../User/')
import models
'''
#@csrf_protect
def webregist(req):
    Method = req.method
    if Method == 'POST':
        #如果有post提交的动作，就将post中的数据赋值给uf，供该函数使用
        uf = UserForm(req.POST)
        if uf.is_valid():
            username = uf.cleaned_data['username']
            password = uf.cleaned_data['password']

            try:
                registJudge = User.objects.filter(username=username).get().username
                return render_to_response('regist.html',{'registJudge':registJudge})
            except :
                registAdd = User.objects.create(username=username,password=password)
            #registAdd = User.objects.get_or_create(username=username,password=password)[1]
            #if registAdd == False:
                return render_to_response('regist.html',{'registAdd':registAdd,'username':username})
    else:
        uf = UserForm()
    #return render_to_response('regist.html',{'uf':uf,'Method':Method})
    return render(req,'regist.html',{'uf':uf,'Method':Method})
	
#@csrf_protect
def weblogin(req):
    if req.user.is_authenticated() == True:
        username = req.user.username
        print username
        print "redirect index"
        return render_to_response('index.html',{'username':username})
    if req.method == 'POST':
        uf = UserForm(req.POST)
        if uf.is_valid():
            username = uf.cleaned_data['username']
            content = Users.login(req).content
            status = json.loads(content)['status_code']
            if status == 0:
                response = HttpResponseRedirect('/web/index/')
                response.set_cookie('cookie_username',username,3600)
                return response
            else:
                return HttpResponseRedirect('/web/login/')
      
    uf = UserForm()
    return render(req,'login.html',{'uf':uf})


def webindexid(req, groupid):
    if req.user.is_authenticated() == False:
        return HttpResponseRedirect('/web/login/')
    username = req.user.username
    groups_json = json.loads(getUsergroups(req).content)
    groups = groups_json['joinedgroups']
    print username
    print groups   
    cur_group = None
    validgroupid = False
    for group in groups:
        if int(groupid) == group['groupid']:
            validgroupid = True
            cur_group = group
            break
    if validgroupid == False:
        cur_group = groups[0]
    return render_to_response('index.html',{'username':username, 'groups':groups, "cur_group":cur_group})

def webindex(req):
    if req.user.is_authenticated() == False:
        return HttpResponseRedirect('/web/login/')
    return webindexid(req, 0)

def weblogout(req):
    #Users.logout(req)
    auth.logout(req)
    req.session.clear()
    response = HttpResponseRedirect('/web/login/')
    response.delete_cookie('cookie_username')
    return  response
