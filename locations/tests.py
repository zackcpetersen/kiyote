import os
from django.conf import settings
from django_tenants.test.cases import FastTenantTestCase

from locations.models import Location
from locations.views import LocationHandler


class LocationTests(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None
        location_handler = LocationHandler(os.path.join(
            settings.PROJECT_ROOT, 'locations/test_locations.csv'))
        location_handler.generate_locations()

    def test_location_creation(self):
        locations = Location.objects.all()

        self.assertEqual(locations.first().scope, 'planet')
        self.assertEqual(locations.first().code, 'earth')
        self.assertEqual(locations.first().parent, None)
        self.assertEqual(locations.last().scope, 'postal_code')
        self.assertEqual(locations.last().code, '36091')
        self.assertEqual(locations.last().parent.code, 'verbena')
        self.assertEqual(locations.last().parent.parent.code, 'al')
        self.assertEqual(locations.last().parent.parent.parent.code, 'us')
        self.assertEqual(locations.last().parent.parent.parent.parent.code,
                         'earth')
        self.assertEqual(locations.count(), 24)

    def test_validate_locations(self):
        location = '36008'
        ancestors = ['booth', 'al']

        location_check = Location.objects.get(code=location, parent__code=ancestors[0])
        check_valid = Location.validate_location(location, ancestors)

        self.assertEqual(check_valid, location_check)
