from django.contrib import admin

from billing import models

admin.site.register(models.XeroClientCredentials, admin.ModelAdmin)
admin.site.register(models.InvoiceBaseModel, admin.ModelAdmin)
admin.site.register(models.ReceivableLineItem, admin.ModelAdmin)
admin.site.register(models.Receivable, admin.ModelAdmin)
admin.site.register(models.PayableLineItem, admin.ModelAdmin)
admin.site.register(models.Payable, admin.ModelAdmin)
admin.site.register(models.BaseBillingIntegration, admin.ModelAdmin)
admin.site.register(models.BillingIntegrationError, admin.ModelAdmin)
