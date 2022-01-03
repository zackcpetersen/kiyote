from django.contrib import admin

from deliveries.models import BaseDelivery, BuyerDelivery, IntegrationDelivery

admin.site.register(BaseDelivery, admin.ModelAdmin)
admin.site.register(BuyerDelivery, admin.ModelAdmin)
admin.site.register(IntegrationDelivery, admin.ModelAdmin)
