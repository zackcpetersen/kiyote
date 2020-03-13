from django.contrib import admin

from partners.models import PartnerContract, Campaign

from mptt.admin import DraggableMPTTAdmin


class PartnerAdmin(admin.ModelAdmin):
    pass


admin.site.register(PartnerContract, DraggableMPTTAdmin)
admin.site.register(Campaign, PartnerAdmin)
