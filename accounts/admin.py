from django.contrib import admin
from accounts.models import UserAvatar
from accounts.models import UserChangeLog

admin.site.register(UserAvatar, admin.ModelAdmin)
admin.site.register(UserChangeLog)
