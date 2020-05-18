from django.contrib import admin
from mptt.admin import DraggableMPTTAdmin

from partners.models import PartnerContract, Campaign, Channel, \
    PricingTierGroup, PricingTier


class PartnerAdmin(admin.ModelAdmin):
    pass


admin.site.register(Campaign, PartnerAdmin)
admin.site.register(Channel, PartnerAdmin)
admin.site.register(PartnerContract, DraggableMPTTAdmin)
admin.site.register(PricingTier, PartnerAdmin)
admin.site.register(PricingTierGroup, PartnerAdmin)
