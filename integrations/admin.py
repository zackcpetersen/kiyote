from django.contrib import admin

from integrations import models as integration_models


class IntegrationSearchAdmin(admin.ModelAdmin):
    readonly_fields = ['integration', 'parent', 'lead', 'converted_params', 'status_code', 'raw_response',
                       'request_body', 'request_headers', 'parsed_response', 'standardized_response',
                       'has_results', 'successful', 'offer_hashes', 'errors', 'data']


admin.site.register(integration_models.ApiIntegrationContract, admin.ModelAdmin)
admin.site.register(integration_models.IntegrationSearch, admin.ModelAdmin)
admin.site.register(integration_models.LeadHoopApiIntegration, admin.ModelAdmin)
admin.site.register(integration_models.LeadHoopIntegrationSearch, IntegrationSearchAdmin)
admin.site.register(integration_models.LeadCurrentApiIntegration, admin.ModelAdmin)
admin.site.register(integration_models.LeadCurrentIntegrationSearch, IntegrationSearchAdmin)
