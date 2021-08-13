from django.contrib import admin

from billing import models

admin.site.register(models.XeroClientCredentials, admin.ModelAdmin)
