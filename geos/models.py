from django.db import models

from locations.models import Location
from locations import constants as locations_constants


class Geo(models.Model):
    locations = models.ManyToManyField('locations.Location', blank=True,
                                       null=True)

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

    def check_postal_code(self, postal_code):
        postal_code_location = Location.objects.get(code=postal_code)
        found_postal_code = self.locations.filter(pk=postal_code_location.pk)
        return found_postal_code
