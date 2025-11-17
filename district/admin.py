from django.contrib import admin
from Users.models import Users
from BBS.models import BBS
from Mgmt_BBS.models import Mgmt_BBS
admin.sit.register(Mgmt_BBS)
admin.site.register(Users)
admin.site.register(BBS)
