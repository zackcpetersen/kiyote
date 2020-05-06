from django.contrib import admin

from partners.models import PartnerContract, Campaign, Channel

from mptt.admin import DraggableMPTTAdmin


class PartnerAdmin(admin.ModelAdmin):
    pass


admin.site.register(Campaign, PartnerAdmin)
admin.site.register(Channel, PartnerAdmin)
admin.site.register(PartnerContract, DraggableMPTTAdmin)
