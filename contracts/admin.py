from django.contrib import admin

from contracts.models import ContractRelation, Tag

admin.site.register(ContractRelation, admin.ModelAdmin)
admin.site.register(Tag, admin.ModelAdmin)
