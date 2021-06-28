from django.contrib import admin

from search import models as search_models

admin.site.register(search_models.ParentSearch, admin.ModelAdmin)
admin.site.register(search_models.InternalSearch, admin.ModelAdmin)
