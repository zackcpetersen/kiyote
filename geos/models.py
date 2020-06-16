from django.db import models

from locations.models import Location
from locations import constants as locations_constants


class Geo(models.Model):
    locations = models.ManyToManyField('locations.Location')

    def __bool__(self):
        return self.locations.exists()

    @staticmethod
    def get_locations_by_codes(codes):
        world = Location.objects.get(scope=locations_constants.SCOPE_PLANET)
        locations = Location.objects.filter(code__in=codes, world=world)
        return locations

    def save_locations(self, locations):
        for location in locations:
            self.locations.add(location)
        self.save()

    def check_location(self, location):
        if isinstance(location, Location):
            code = location.code
        else:
            code = location
        found_location = self.locations.filter(code=code)
        return found_location
