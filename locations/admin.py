from django.contrib import admin
from locations.models import Location


class LocationsAdmin(admin.ModelAdmin):
    pass


admin.site.register(Location, LocationsAdmin)
