from django.db import models

from geos.exceptions import GeoContractNotFoundException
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
        code = location.code if isinstance(location, Location) else location
        return self.locations.filter(code=code)

    @property
    def get_geo_contract(self):
        if hasattr(self, 'buyercontract'):
            geo_contract = self.buyercontract
        elif hasattr(self, 'offercontract'):
            geo_contract = self.offercontract
        elif hasattr(self, 'apiintegrationcontract'):
            geo_contract = self.apiintegrationcontract
        else:
            raise GeoContractNotFoundException(self)
        return geo_contract
    