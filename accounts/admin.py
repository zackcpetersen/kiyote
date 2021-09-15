from django.contrib import admin
from accounts.models import UserAvatar

admin.site.register(UserAvatar, admin.ModelAdmin)
