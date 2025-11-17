# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import os
import platform
import datetime

def mvfile(src, dstdir):
    print "Enter mvfile.."
    if os.path.isfile(src) == False:
        print "move file failed. src file does not exist."
        return
    if dstdir == '':
        print "dstdir is empty."
        return        
    if platform.system() == 'Windows':
        src = convertpathtoWindows(src)
        dstdir = convertpathtoWindows(dstdir)
    if os.path.isdir(dstdir) == False:
        os.makedirs(dstdir)
    cmd = ''
    filename = os.path.basename(src)
    brenamefile = 0 
    if os.path.isfile(os.getcwd() + os.path.sep + dstdir + os.path.sep + filename) == False:
        #print "mvfile: Filename do not cofflict"
        if platform.system() == 'Windows':
            cmd = 'move ' + src + ' ' + dstdir
        elif platform.system() == 'Linux':
            cmd = 'mv ' + src + ' ' + dstdir
    else:
        print "mvfile: filename cofflict"
        brenamefile = 1
        filename_new = filename + 'upload_' + str(datetime.datetime.now()).replace(' ', '_')
        print "rename " + filename + " with " + filename_new
        dstfilepath = dstdir + os.path.sep + filename_new
        if platform.system() == 'Windows':
            cmd = 'move ' + src + ' ' + dstfilepath
        elif platform.system() == 'Linux':
            cmd = 'mv ' + src + ' ' + dstfilepath
    retfilename = ""
    if brenamefile == 1:
        retfilename = filename_new
    else:
        retfilename = filename 
    return brenamefile, retfilename, os.system(cmd)

def convertpathtoWindows(path):
    if path.find('/'):
        return path.replace('/', os.path.sep)
    return path
    

# Create your tests here.
