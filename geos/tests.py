import json
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer
from clients.models import Client
from geos.models import Geo
from locations import constants as locations_constants
from locations.models import Location
from partners.models import Campaign, PartnerContract
from products.models import Product


class BaseGeoVendabilityTest(TenantTestCase):
    def setUp(self):
        User.objects.create_user(email='test@gmail.com', first_name='test',
                                 last_name='test', password='test')
        self.c = TenantClient(self.tenant)
        self.c.login(username='test@gmail.com', password='test')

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
        self.location3 = Location.objects.create(
            name='90210', code='90210',
            scope=locations_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        client1 = Client.objects.create(name='Client1', slug='client1')
        geo1 = Geo.objects.create()
        geo2 = Geo.objects.create()
        bc1 = BuyerContract.objects.create(
            name='BuyerContract1', geo=geo1, client=client1, parent=None)
        bc1.geo.locations.set([self.location2])
        bc1.save()
        bc2 = BuyerContract.objects.create(
            name='BuyerContract2', geo=geo2, client=client1, parent=bc1)
        bc2.geo.locations.set([self.location3])
        bc2.save()
        product1 = Product.objects.create(name='Product1')
        product2 = Product.objects.create(name='Product2')
        Offer.objects.create(name='Offer1', contract=bc1, product=product1)
        Offer.objects.create(name='Offer2', contract=bc2, product=product2)
        pc1 = PartnerContract.objects.create(name='PartnerContract1',
                                             client=client1, parent=None)
        self.campaign1 = Campaign.objects.create(contract=pc1,
                                                 name='Campaign1',
                                                 code='campaign1')

    def test_failed_geo_vendability(self):
        failed_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, self.location1.code))

        self.assertEqual(
            json.loads(json.dumps(failed_geo_vendability_response.json())),
            {"offers": []}
        )

    def test_base_geo_vendability(self):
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
        nested_contract_geo_vendability_response = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, self.location3.code))

        self.assertEqual(
            json.loads(json.dumps(nested_contract_geo_vendability_response.json())),
            {"offers": [
                {"name": "Offer2",
                 "pk": 6,
                 "contract": 6,
                 "product": 6,
                 "form": []}
            ]}
        )
