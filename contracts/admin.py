from django.contrib import admin

from contracts.models import ContractRelationship


class ContractsAdmin(admin.ModelAdmin):
    pass


admin.site.register(ContractRelationship, ContractsAdmin)
