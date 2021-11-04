from django.contrib import admin

from billing import models


class BillingIntegrationErrorAdmin(admin.ModelAdmin):
    readonly_fields = ['integration', 'error']


admin.site.register(models.XeroClientCredentials, admin.ModelAdmin)
admin.site.register(models.ReceivableLineItem, admin.ModelAdmin)
admin.site.register(models.Receivable, admin.ModelAdmin)
admin.site.register(models.PayableLineItem, admin.ModelAdmin)
admin.site.register(models.Payable, admin.ModelAdmin)
admin.site.register(models.BillingIntegrationError, BillingIntegrationErrorAdmin)
