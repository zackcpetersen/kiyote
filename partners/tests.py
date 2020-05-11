from datetime import datetime

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer
from caps.models import MonthCap, DayCap
from clients.models import Client
from contracts.models import ContractRelation
from leads.models import Lead
from partners.constants import calendar
from partners.models import Campaign, Channel, PartnerContract, PricingTierGroup, \
    PricingTier
from products.models import Product


class PartnerContractSuppressionTest(TenantTestCase):
    def setUp(self):
        self.client = Client.objects.create(name='Powerlifting Gyms',
                                            slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract_parent,
            partner_contract=self.partner_contract_parent,
            suppressed=True)

    def test_is_suppressed(self):
        """Test PartnerContractSuppressionMixin.is_suppressed"""
        self.assertTrue(self.partner_contract_parent.is_suppressed(
            self.buyer_contract_parent))


class PartnerContractCapsTest(TenantTestCase):
    def setUp(self):
        # Create Client
        self.client = Client.objects.create(name='Powerlifting Gyms',
                                            slug='powerlifting-gym')

        # Create PartnerContracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Powerlifters of Utah')

        # Create BuyerContract
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Capped Utah Gyms')

        # Create Campaign object
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='Operation Quarantine Get-Swole',
            code='get-swole')

        # Create Product
        self.product = Product.objects.create(name='Quarantine Muscle Egg')

        # Create Offer object
        self.offer_capped = Offer.objects.create(
            name='Capped Swole Delivery To Your Door',
            contract=self.buyer_contract,
            product=self.product)

        self.month_date = datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=pytz.UTC)
        self.day_date = datetime(2020, 3, 31, 20, 26, 0, 0, tzinfo=pytz.UTC)

        # Create Caps
        self.month_cap = MonthCap.objects.create(
            parent=self.partner_contract.caps, date=self.month_date.date(),
            limit=5)

        self.day_cap = DayCap.objects.create(parent=self.partner_contract.caps,
                                             date=self.day_date.date(),
                                             limit=5)

        # create user
        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test')

    def test_caps_before_limit(self):
        # month_cap_is_capped
        self.assertEqual(self.partner_contract.month_cap_is_capped(
            self.month_date.date())[0], False)
        # day_cap_is_capped
        self.assertEqual(self.partner_contract.day_cap_is_capped(
            self.day_date.date())[0], False)
        # month_cap_leads_count
        self.assertEqual(self.partner_contract.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date.date())), 0)
        # day_cap_leads_count
        self.assertEqual(self.partner_contract.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date.date())), 0)
        # month_cap_leads_sold_count
        self.assertEqual(self.partner_contract.month_cap_leads_sold_count(
            MonthCap.objects.get(date=self.month_date.date())), 0)
        # day_cap_leads_sold_count
        self.assertEqual(self.partner_contract.day_cap_leads_sold_count(
            DayCap.objects.get(date=self.day_date.date())), 0)

    def test_caps_after_limit(self):
        self.create_leads()
        # month_cap_is_capped
        self.assertEqual(self.partner_contract.month_cap_is_capped(
            self.month_date.date())[0], True)
        # day_cap_is_capped
        self.assertEqual(self.partner_contract.day_cap_is_capped(
            self.day_date.date())[0], True)
        # month_cap_leads_count
        self.assertEqual(self.partner_contract.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date)), 5)
        # day_cap_leads_count
        self.assertEqual(self.partner_contract.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date)), 5)
        # month_cap_leads_sold_count
        self.assertEqual(self.partner_contract.month_cap_leads_sold_count(
            MonthCap.objects.get(date=self.month_date.date())), 5)
        # day_cap_leads_sold_count
        self.assertEqual(self.partner_contract.day_cap_leads_sold_count(
            DayCap.objects.get(date=self.day_date.date())), 5)
        # lead_count_by_month_queryset
        self.assertEqual(
            self.partner_contract.lead_count_by_month_queryset(
                1, self.month_date)[0]['leads'], 5)
        # lead_count_by_day_queryset
        self.assertEqual(
            self.partner_contract.lead_count_by_day_queryset(
                1, self.day_date)[0]['leads'], 5)
        # sold_leads_count_by_month_queryset
        self.assertEqual(
            self.partner_contract.sold_leads_by_month_queryset(
                1, self.month_date)[0]['leads'], 5)
        # sold_leads_count_by_day_queryset
        self.assertEqual(
            self.partner_contract.sold_leads_by_day_queryset(
                1, self.day_date)[0]['leads'], 5)

    def test_partner_caps_calendar_creation(self):
        """
        Test Creation Of Buyer Contract Caps Calendar to make sure caps, suppressions,
        is_capped,  and leads all return correct values for month and day
        """
        self.create_leads()

        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        caps_calendar_response = self.c.get(
            '/api/caps-calendar/partners/', data={
                'partner_contract': self.partner_contract.pk,
                'date': self.day_date.date().strftime('%Y-%m-%d')
            })

        self.assertEqual(caps_calendar_response.json(), calendar)

        month_date = self.month_date.date()
        day_date = self.day_date.date()

        for month in calendar['month_caps']:
            if month['date'] == month_date.strftime('%Y-%m-%d'):
                month_limit = month['limit']
                month_leads = month['leads']
                month_is_capped = month['is_capped']
                for day in month['day_caps']:
                    if day['date'] == day_date.strftime('%Y-%m-%d'):
                        day_limit = day['limit']
                        day_leads = day['leads']
                        day_is_capped = day['is_capped']

        # test month_cap_is_capped & day_cap_is_capped vs caps calendar
        self.assertEqual(self.partner_contract.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(self.partner_contract.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(self.partner_contract.month_cap_leads_sold_count(
            MonthCap.objects.get(date=month_date)), month_leads)
        self.assertEqual(self.partner_contract.day_cap_leads_sold_count(
            DayCap.objects.get(date=day_date)), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(self.partner_contract.caps.monthcap_set.get(
            date=month_date).limit, month_limit)
        self.assertEqual(self.partner_contract.caps.daycap_set.get(
            date=day_date).limit, day_limit)

    def create_leads(self):
        for i in range(1, 6):
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_capped,
                data={'email': 'capped_lead_{}@gmail.com'.format(i)})

        for lead in Lead.objects.filter(campaign=self.campaign,
                                        offer=self.offer_capped):
            lead.created_at = self.day_date
            lead.sold_at = self.day_date
            lead.save()


class PartnerChannelTest(TenantTestCase):
    def setUp(self):
        # Create Client
        self.client = Client.objects.create(
            name='The Best Client', slug='best-client')

        # Create Channel
        self.channel = Channel.objects.create(name="My Channel")
        self.channel_secondary = Channel.objects.create(name='My Other Channel')

        # Create Partner Contracts
        self.partner_contract_channel = PartnerContract.objects.create(
            client=self.client, name='PC Channel', channel=self.channel)
        self.partner_contract_no_channel = PartnerContract.objects.create(
            client=self.client, name='PC No Channel')

        self.channel_url = '/api/channels/'
        self.partner_url = '/api/partners/'

        self.user = User.objects.create_user(email='pricing-tier-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_partner_contract_in_channel(self):
        self.assertEqual(self.partner_contract_channel.channel, self.channel)
        self.assertEqual(self.partner_contract_no_channel.channel, None)

    def test_channel_api(self):
        channel_data = {'name': 'test channel'}
        self.c.post(self.channel_url, channel_data)
        assert_data = [{'id': 1, 'name': 'My Channel'}, {'id': 2, 'name': 'test channel'}]
        channel_response = self.c.get(self.channel_url)

        self.assertEqual(channel_response.json(), assert_data)

    def test_partner_channel_api(self):
        self.c.patch('{}{}/'.format(
            self.partner_url, self.partner_contract_no_channel.pk),
            content_type='application/json',
            data={'channel': self.channel_secondary.pk})
        partner_response = self.c.get('{}{}/'.format(
            self.partner_url, self.partner_contract_no_channel.pk))
        self.assertEqual(partner_response.json().get('channel'), 2)


class PricingTierTest(TenantTestCase):
    def setUp(self):
        # Create User & login
        self.user = User.objects.create_user(email='pricing-tier-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        self.group_api_url = '/api/pricing-tier-groups/'
        self.tier_api_url = '/api/pricing-tiers/'

    def test_pricing_tier_api(self):
        # Check that nothing exists yet
        group_response = self.c.get(self.group_api_url)
        self.assertEqual([], group_response.json())

        tier_response = self.c.get(self.tier_api_url)
        self.assertEqual([], tier_response.json())

        # Create Pricing Tier Group and Tiers
        group_data = {'name': 'test pricing tier'}
        group_creation_response = self.c.post(self.group_api_url, data=group_data)
        group_data.update({'id': 1})
        self.assertEqual(group_creation_response.json(), group_data)

        tier_data = {'lower_bound': '0.00',
                     'upper_bound': '10.99',
                     'payout': '2.50',
                     'payout_type': 'Absolute',
                     'pricing_tier_group': 1}
        tier_creation_response = self.c.post(self.tier_api_url, data=tier_data)
        tier_data.update({'id': 1})
        self.assertEqual(tier_creation_response.json(), tier_data)

        # Get request to check if they exist now
        group_response_post_creation = self.c.get(self.group_api_url)
        self.assertEqual([group_data], group_response_post_creation.json())

        tier_response_post_creation = self.c.get(self.tier_api_url)
        self.assertEqual([tier_data], tier_response_post_creation.json())
