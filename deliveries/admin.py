from django.contrib import admin

from deliveries.models import BuyerDelivery


class DeliveriesAdmin(admin.ModelAdmin):
    pass


admin.site.register(BuyerDelivery, DeliveriesAdmin)
