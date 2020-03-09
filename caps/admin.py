from django.contrib import admin

from caps.models import Caps, DayCap, MonthCap


class CapsAdmin(admin.ModelAdmin):
    pass


admin.site.register(Caps, CapsAdmin)
admin.site.register(DayCap, CapsAdmin)
admin.site.register(MonthCap, CapsAdmin)