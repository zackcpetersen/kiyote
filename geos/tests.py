import os
import json
from datetime import datetime
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.exceptions import BuyerContractGeoNotAllowedException
from buyers.models import BuyerContract, Offer
from clients.models import Client
from locations import constants as locations_constants
from locations.models import Location
from partners.models import Campaign, PartnerContract
from products.models.core_models import Brand, Product, ProductGroup


class GeoSaveTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=locations_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.location1 = Location.objects.create(
            name='10010', code='10010',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)
        self.location2 = Location.objects.create(
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        self.client1 = Client.objects.create(name='Client1', slug='client1')
        self.buyer_contract1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None)
        self.buyer_contract2 = BuyerContract.objects.create(
            name='BuyerContract2', client=self.client1,
            parent=self.buyer_contract1)

    def test_adding_location(self):
        self.buyer_contract1.geo.locations.add(self.location1)
        self.buyer_contract1.geo.save()

        self.assertEqual(self.buyer_contract1.geo.locations.first(),
                         self.location1)

        self.buyer_contract2.geo.locations.add(self.location2)

        with self.assertRaises(BuyerContractGeoNotAllowedException):
            self.buyer_contract2.geo.save()


class GeoVendabilityTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=locations_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.client1 = Client.objects.create(name='Client1', slug='client1')
        self.pc1 = PartnerContract.objects.create(name='PartnerContract1',
                                                  client=self.client1,
                                                  parent=None)
        self.campaign1 = Campaign.objects.create(contract=self.pc1,
                                                 name='Campaign1',
                                                 code='campaign1')

    def test_failed_geo_vendability(self):
        location1 = Location.objects.create(
            name='10010', code='10010',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        failed_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, location1.code))

        self.assertEqual(
            json.loads(json.dumps(failed_geo_vendability_response.json())),
            {'brands': [], 'num_brands': 0, 'num_offers': 0}
        )

    def test_base_geo_vendability(self):
        location2 = Location.objects.create(
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        self.bc1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None)
        self.bc1.geo.locations.add(location2)
        self.bc1.save()

        brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')

        product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=brand, vertical='solar', created_at=datetime.now(),
            updated_at=datetime.now())

        product1 = Product.objects.create(name='Product1',
                                          short_description='testing',
                                          product_group=product_group)
        Offer.objects.create(name='Offer1', contract=self.bc1,
                             product=product1)

        base_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, location2.code))

        self.assertEqual(
            json.loads(json.dumps(base_geo_vendability_response.json())),
            {'brands': [], 'num_brands': 0, 'num_offers': 0}
        )

    def test_nested_contract_geo_vendability(self):
        location3 = Location.objects.create(
            name='90210', code='90210',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        self.bc2 = BuyerContract.objects.create(
            name='BuyerContract2', client=self.client1, parent=None)
        self.bc3 = BuyerContract.objects.create(
            name='BuyerContract3', client=self.client1, parent=self.bc2)
        self.bc3.geo.locations.add(location3)
        self.bc3.save()

        brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')

        product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=brand, vertical='solar', created_at=datetime.now(),
            updated_at=datetime.now())

        product2 = Product.objects.create(name='Product2',
                                          short_description='testing',
                                          product_group=product_group)
        Offer.objects.create(name='Offer2', contract=self.bc2,
                             product=product2)

        nested_contract_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, location3.code))

        self.assertEqual(
            json.loads(json.dumps(nested_contract_geo_vendability_response.json())),
            {'brands': [], 'num_brands': 0, 'num_offers': 0}
        )


class GeoApiTest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=locations_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.client1 = Client.objects.create(name='Client1', slug='client1')

        self.location1 = Location.objects.create(
            name='United States', code='us',
            scope=locations_constants.SCOPE_COUNTRY, parent=self.earth,
            world=self.earth)
        self.location2 = Location.objects.create(
            name='Utah', code='ut',
            scope=locations_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        self.location3 = Location.objects.create(
            name='Salt Lake City', code='salt lake city',
            scope=locations_constants.SCOPE_CITY, parent=self.location2,
            world=self.earth)
        self.location4 = Location.objects.create(
            name='Sandy', code='sandy',
            scope=locations_constants.SCOPE_CITY, parent=self.location2,
            world=self.earth)
        self.location5 = Location.objects.create(
            name='Alabama', code='al',
            scope=locations_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        self.location6 = Location.objects.create(
            name='Autaugaville', code='autaugaville',
            scope=locations_constants.SCOPE_CITY, parent=self.location5,
            world=self.earth)

    def test_flat_list_add_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location3 = Location.objects.create(
            name='84111', code='84111',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location4 = Location.objects.create(
            name='84070', code='84070',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location4,
            world=self.earth)
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None)
        locations_flat_list = '{},{},{},{}'.format(location1.code,
                                                   location2.code,
                                                   location3.code,
                                                   location4.code)
        add_locations_response = self.c.post('/api/geo-add-location/', {
            'geo': bc1.geo.pk,
            'locations': locations_flat_list
        })

        self.assertEqual(
            json.loads(json.dumps(add_locations_response.json())),
            "Locations <TreeQuerySet [<Location: 84101>, <Location: 84105>, "
            "<Location: 84111>, <Location: 84070>]> added to Geo object (5)"
        )

        nuke_replace_locations_response = self.c.post(
            '/api/geo-add-location/',
            {
                'geo': bc1.geo.pk,
                'locations': location4.code,
                'nuke_replace': True
            })

        self.assertEqual(
            json.loads(json.dumps(nuke_replace_locations_response.json())),
            "All locations removed for Geo object (5). Locations "
            "<TreeQuerySet [<Location: 84070>]> added to Geo object (5)"
        )

    def test_city_not_allowed_add_locations(self):
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None)
        locations_flat_list = '{},{}'.format(self.location3.code,
                                             self.location4.code)
        city_not_allowed_response = self.c.post('/api/geo-add-location/', {
            'geo': bc1.geo.pk,
            'locations': locations_flat_list
        })

        self.assertEqual(
            json.loads(json.dumps(city_not_allowed_response.json())),
            {
                "detail": "Adding locations by city code not allowed: ['salt "
                          "lake city', 'sandy']"
            }
        )

    def test_flat_list_remove_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None)
        bc1.geo.locations.add(location1, location2)
        bc1.save()

        locations_flat_list = '{},{}'.format(location1.code, location2.code)
        remove_locations_response = self.c.post('/api/geo-remove-location/', {
            'geo': bc1.geo.pk,
            'locations': locations_flat_list
        })

        self.assertEqual(
            json.loads(json.dumps(remove_locations_response.json())),
            "Locations <TreeQuerySet [<Location: 84101>, <Location: 84105>]> "
            "removed from Geo object (6)"
        )

    def test_csv_upload_add_locations(self):
        Location.objects.create(
            name='36003', code='36003',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location6,
            world=self.earth)

        filepath = os.path.join(settings.PROJECT_ROOT,
                                'locations/test_locations.csv')
        csv_content = b'iso;country;region1;locality;postcode;iso2\nUS;United States;Alabama;Autaugaville;36003;US-AL'
        csv_file = SimpleUploadedFile(name=filepath, content=csv_content,
                                      content_type='text/csv')

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None)

        add_csv_upload_locations_response = self.c.post(
            '/api/geo-add-location/', {'geo': bc1.geo.pk,
                                       'csv_file': csv_file})
        self.assertEqual(
            json.loads(json.dumps(add_csv_upload_locations_response.json())),
            "Locations <TreeQuerySet [<Location: 36003>]> added to "
            "Geo object (4)"
        )

    def test_csv_download_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None)
        bc1.geo.locations.add(location1, location2)
        bc1.save()

        csv_download_locations_response = self.c.get(
            '/api/geo-download-locations/?geo={}'.format(bc1.geo.pk))
        self.assertEqual(csv_download_locations_response.content,
                         b'iso;country;region1;locality;postcode;iso2\r\nUS;United States;Utah;Salt Lake City;84101;US-UT\r\nUS;United States;Utah;Salt Lake City;84105;US-UT\r\n')

    def test_csv_download_failed_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None)
        bc1.geo.locations.add(location1, location2)
        bc1.save()

        csv_download_locations_response = self.c.get(
            '/api/geo-download-locations/?geo={}'.format('50'))
        self.assertEqual(
            json.loads(json.dumps(csv_download_locations_response.json())),
            {'geo': [
                'Select a valid choice. That choice is not one of the '
                'available choices.']
            }
        )
