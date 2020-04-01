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

        try:
            self.buyer_contract2.geo.locations.add(self.location2)
            self.buyer_contract2.geo.save()
        except BuyerContractGeoNotAllowedException as e:
            self.assertEqual(str(e), 'Geo locations not allowed for Geo '
                                     'object (2). Family BuyerContract '
                                     '[<BuyerContract: BuyerContract1 (1)>] '
                                     'already has locations')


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
