import calendar
from datetime import datetime, date
from decimal import Decimal

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, BuyerGroup, Offer
from clients.models import Client as ClientModel
from deliveries.models import BuyerDelivery
from leads.models import Lead
from partners.models import Campaign, PartnerContract, PricingTier, PricingTierGroup
from products.models import Product


class CapsTests(TenantTestCase):
    def setUp(self):
        # # Create Clients
        # self.client = ClientModel.objects.create(
        #     name='Regular Client', slug='regular')

        # # Create BuyerContracts
        # self.buyer_contract = BuyerContract.objects.create(
        #     client=self.client,
        #     name='Online Fitness',
        #     rpl=Decimal(10.0)
        # )
        # self.buyer_contract_secondary = BuyerContract.objects.create(
        #     client=self.client,
        #     name='Home Workouts',
        # )
        #
        # # Create Partner Contracts
        # self.partner_contract = PartnerContract.objects.create(
        #     client=self.client,
        #     name='PC Main'
        # )
        # self.partner_contract_secondary = PartnerContract.objects.create(
        #     client=self.client,
        #     name='PC Secondary'
        # )

        # # Create Campaigns
        # self.campaign = Campaign.objects.create(
        #     contract=self.partner_contract,
        #     name='Operation Quarantine Get-Swole',
        #     code='get-swole')
        #
        # # Create Product
        # self.product = Product.objects.create(name='Quarantine Muscle Egg')
        #
        # # Create Offers
        # self.offer = Offer.objects.create(
        #     name='Swole Delivery To Your Utah Door',
        #     contract=self.buyer_contract,
        #     product=self.product)
        # self.offer_secondary = Offer.objects.create(
        #     name='Secondary Offer',
        #     contract=self.buyer_contract_secondary,
        #     product=self.product
        # )
        #
        # # Create Leads
        # self.lead = Lead.objects.create(
        #     campaign=self.campaign,
        #     offer=self.offer,
        #     data={'email': 'test@gmail.com'})
        #
        # Lead.objects.create(
        #     campaign=self.campaign,
        #     offer=self.offer_secondary,
        #     data={'email': 'notha_test@msn.net'}
        # )

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        # Misc
        self.month_date = datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=pytz.UTC)
        self.day_date = datetime(2020, 3, 31, 20, 26, 0, 0, tzinfo=pytz.UTC)
        self.caps_url = '/api/caps/'
        self.day_cap_url = '/api/day-cap/'
        self.month_cap_url = '/api/month-cap/'

    def test_cap_creation(self):
        # Test that no caps exist yet
        caps_get_response = self.c.get(self.caps_url)
        self.assertFalse(caps_get_response.json())

        # Create parent cap
        caps_post_response = self.c.post(self.caps_url)
        self.assertEqual(caps_post_response.json()['pk'], 1)

        # Create Month and Day caps
        month_cap_data = {
            'date': date.today().replace(day=1),
            'limit': 420,
            'parent': 1
        }
        month_cap_post_response = self.c.post(
            self.month_cap_url,
            content_type='application/json',
            data=month_cap_data
        )
        # Test month cap limits match
        self.assertEqual(month_cap_post_response.json()['limit'], 420)

        day_cap_data = {
            'date': date.today(),
            'limit': 69,
            'parent': 1
        }
        day_cap_post_response = self.c.post(
            self.day_cap_url,
            content_type='application/json',
            data=day_cap_data
        )
        # Test that day cap limits match
        self.assertEqual(day_cap_post_response.json()['limit'], 69)

