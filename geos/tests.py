import json
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.exceptions import BuyerContractGeoNotAllowedException
from buyers.models import BuyerContract, Offer
from clients.models import Client
from locations import constants as locations_constants
from locations.models import Location
from partners.models import Campaign, PartnerContract
from products.models import Product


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
        self.location1 = Location.objects.create(
            name='10010', code='10010',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        failed_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, self.location1.code))

        self.assertEqual(
            json.loads(json.dumps(failed_geo_vendability_response.json())),
            {"offers": []}
        )

    def test_base_geo_vendability(self):
        self.location2 = Location.objects.create(
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        self.bc1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None)
        self.bc1.geo.locations.add(self.location2)
        self.bc1.save()

        product1 = Product.objects.create(name='Product1')
        Offer.objects.create(name='Offer1', contract=self.bc1,
                             product=product1)

        base_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, self.location2.code))

        self.assertEqual(
            json.loads(json.dumps(base_geo_vendability_response.json())),
            {"offers": [
                {"name": "Offer1",
                 "pk": 1,
                 "contract": 1,
                 "product": 1,
                 "form": []}
            ]}
        )

    def test_nested_contract_geo_vendability(self):
        self.location3 = Location.objects.create(
            name='90210', code='90210',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        self.bc2 = BuyerContract.objects.create(
            name='BuyerContract2', client=self.client1, parent=None)
        self.bc3 = BuyerContract.objects.create(
            name='BuyerContract3', client=self.client1, parent=self.bc2)
        self.bc3.geo.locations.add(self.location3)
        self.bc3.save()

        product2 = Product.objects.create(name='Product2')
        Offer.objects.create(name='Offer2', contract=self.bc2,
                             product=product2)

        nested_contract_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, self.location3.code))

        self.assertEqual(
            json.loads(json.dumps(nested_contract_geo_vendability_response.json())),
            {"offers": [
                {"name": "Offer2",
                 "pk": 2,
                 "contract": 2,
                 "product": 2,
                 "form": []}
            ]}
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

        self.bc1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None)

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
            name='84101', code='84101',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        self.location5 = Location.objects.create(
            name='84105', code='84105',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        self.location6 = Location.objects.create(
            name='84111', code='84111',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        self.location7 = Location.objects.create(
            name='Sandy', code='sandy',
            scope=locations_constants.SCOPE_CITY, parent=self.location2,
            world=self.earth)
        self.location8 = Location.objects.create(
            name='84070', code='84070',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.location7,
            world=self.earth)

    def test_flat_list_add_locations(self):
        locations_flat_list = '{},{},{},{}'.format(self.location4.code,
                                                   self.location5.code,
                                                   self.location6.code,
                                                   self.location8.code)
        add_locations_response = self.c.post('/api/geo-add-location/', {
            'geo': self.bc1.geo.pk,
            'locations': locations_flat_list
        })

        self.assertEqual(
            json.loads(json.dumps(add_locations_response.json())),
            "Locations <TreeQuerySet [<Location: 84101>, <Location: 84105>, "
            "<Location: 84111>, <Location: 84070>]> added to Geo object (1)"
        )

        nuke_replace_locations_response = self.c.post(
            '/api/geo-add-location/',
            {
                'geo': self.bc1.geo.pk,
                'locations': self.location8.code,
                'nuke_replace': True
            })

        self.assertEqual(
            json.loads(json.dumps(nuke_replace_locations_response.json())),
            "All locations removed for Geo object (1). Locations "
            "<TreeQuerySet [<Location: 84070>]> added to Geo object (1)"
        )

    def test_city_not_allowed_add_locations(self):
        locations_flat_list = '{},{}'.format(self.location3.code,
                                             self.location7.code)
        city_not_allowed_response = self.c.post('/api/geo-add-location/', {
            'geo': self.bc1.geo.pk,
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
        locations_flat_list = '{},{}'.format(self.location4.code,
                                             self.location5.code)
        remove_locations_response = self.c.post('/api/geo-remove-location/', {
            'geo': self.bc1.geo.pk,
            'locations': locations_flat_list
        })

        self.assertEqual(
            json.loads(json.dumps(remove_locations_response.json())),
            "Locations <TreeQuerySet [<Location: 84101>, <Location: 84105>]> "
            "removed from Geo object (1)"
        )
