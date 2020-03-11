from django.contrib import admin

from contracts.models import ContractRelation


class ContractsAdmin(admin.ModelAdmin):
    pass


admin.site.register(ContractRelation, ContractsAdmin)
