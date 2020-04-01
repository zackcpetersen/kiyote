import json
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer
from clients.models import Client
from locations import constants as locations_constants
from locations.models import Location
from partners.models import Campaign, PartnerContract
from products.models import Product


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

        self.bc1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None)
        self.bc1.geo.locations.set([self.location2])
        self.bc1.save()
        self.bc2 = BuyerContract.objects.create(
            name='BuyerContract2', client=self.client1, parent=self.bc1)
        self.bc2.geo.locations.set([self.location3])
        self.bc2.save()

        product1 = Product.objects.create(name='Product1')
        product2 = Product.objects.create(name='Product2')
        Offer.objects.create(name='Offer1', contract=self.bc1,
                             product=product1)
        Offer.objects.create(name='Offer2', contract=self.bc2,
                             product=product2)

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

    def test_worst_case_geo_vendability(self):
        bc3 = BuyerContract.objects.create(
            name='BuyerContract3', client=self.client1, parent=None)
        bc4 = BuyerContract.objects.create(
            name='BuyerContract4', client=self.client1, parent=bc3)
        bc4.geo.locations.set([self.location2])
        bc4.save()
        bc5 = BuyerContract.objects.create(
            name='BuyerContract5', client=self.client1, parent=bc4)
        bc5.geo.locations.set([self.location3])
        bc5.save()
        bc6 = BuyerContract.objects.create(
            name='BuyerContract6', client=self.client1, parent=bc5)
        bc6.geo.locations.set([self.location1])

        product3 = Product.objects.create(name='Product3')
        product4 = Product.objects.create(name='Product4')
        product5 = Product.objects.create(name='Product5')

        Offer.objects.create(name='Offer3', contract=bc4, product=product3)
        Offer.objects.create(name='Offer4', contract=bc5, product=product4)
        Offer.objects.create(name='Offer5', contract=bc6, product=product5)

        worst_case_geo_vendability = self.c.get(
            '/api/search/?campaign={}&postal_code={}'.format(
                self.campaign1.code, self.location3.code))

        self.assertEqual(
            json.loads(json.dumps(worst_case_geo_vendability.json())),
            {"offers": [
                {"name": "Offer2",
                 "pk": 8,
                 "contract": 8,
                 "product": 8,
                 "form": []},
                {"name": "Offer4",
                 "pk": 10,
                 "contract": 11,
                 "product": 10,
                 "form": []}
            ]}
        )
