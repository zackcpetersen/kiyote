from django.contrib import admin
from geos.models import Geo


class GeosAdmin(admin.ModelAdmin):
    pass


admin.site.register(Geo, GeosAdmin)
