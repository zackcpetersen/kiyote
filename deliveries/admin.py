from django.contrib import admin

from deliveries.models import BuyerDelivery, IntegrationDelivery

admin.site.register(BuyerDelivery, admin.ModelAdmin)
admin.site.register(IntegrationDelivery, admin.ModelAdmin)
