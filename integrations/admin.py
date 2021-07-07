from django.contrib import admin

from integrations import models as integration_models

admin.site.register(integration_models.ApiIntegrationContract, admin.ModelAdmin)
admin.site.register(integration_models.IntegrationSearch, admin.ModelAdmin)
admin.site.register(integration_models.LeadHoopApiIntegration, admin.ModelAdmin)
admin.site.register(integration_models.LeadCurrentApiIntegration, admin.ModelAdmin)
