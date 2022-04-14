from datetime import datetime
from decimal import Decimal

import pytz
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, BuyerGroup, Offer, OfferContract
from caps.models import DayCap, Caps, MonthCap
from clients.models import Client as ClientModel
from contracts import constants as contract_constants
from contracts.models import ContractRelation, Vertical
from deliveries.models import BuyerDelivery, BaseDelivery
from leads.models import Lead
from partners.api import serializers as partner_serializers
from partners.exceptions import PricingTierLowerBoundException, UniquePricingTierException
from partners.models import Campaign, Channel, PartnerContract, PricingTier, \
    PricingTierGroup
from products.models.core_models import Brand, Product, ProductGroup


class PartnerContractTests(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None
        # Create Clients
        self.client = ClientModel.objects.create(
            name='Regular Client', slug='regular')

        # Create Buyer Group
        self.buyer_group = BuyerGroup.objects.create(name='National Gyms')

        # Create BuyerContracts
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client,
            name='Online Fitness',
            buyer_group=self.buyer_group,
            rpl=Decimal(10.0),
            vertical=self.vertical
        )
        self.buyer_contract_secondary = BuyerContract.objects.create(
            client=self.client,
            name='Home Workouts',
            buyer_group=self.buyer_group,
            vertical=self.vertical
        )

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client,
            name='PC Main',
            vertical=self.vertical
        )
        self.partner_contract_secondary = PartnerContract.objects.create(
            client=self.client,
            name='PC Secondary',
            vertical=self.vertical
        )

        # Create Contract Relations
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
            caps=Caps.objects.create()
        )

        # Create Buyer Deliveries
        self.base_delivery_main = BaseDelivery.objects.create(
            type='MockHttpPostDelivery',
            target='https://www.literally-doesnt-matter.com/',
        )
        self.delivery_main = BuyerDelivery.objects.create(
            base_delivery=self.base_delivery_main,
            response_parser='MockResponseParser',

            buyer_contract=self.buyer_contract
        )
        self.delivery_secondary = BuyerDelivery.objects.create(
            base_delivery=self.base_delivery_main,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract
        )

        # Create Caps
        self.month_date = datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=pytz.UTC)
        self.day_date = datetime(2020, 3, 31, 20, 26, 0, 0, tzinfo=pytz.UTC)
        self.caps = Caps.objects.create()
        self.month_cap = MonthCap.objects.create(
            parent=self.caps,
            date=self.month_date.date(),
            limit=5
        )
        self.day_cap = DayCap.objects.create(
            parent=self.caps,
            date=self.day_date.date(),
            limit=5
        )

        # Create Campaigns
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='Operation Quarantine Get-Swole')

        # Create Product
        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')
        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, created_at=datetime.now(),
            updated_at=datetime.now())
        self.product = Product.objects.create(name='Quarantine Muscle Egg',
                                              short_description='testing',
                                              product_group=self.product_group)

        # Create Offers
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Swole Delivery To Your Utah Door',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer_contract_secondary = OfferContract.objects.create(
            client=self.client, name='Secondary Offer',
            parent=self.buyer_contract_secondary,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)
        self.offer_secondary = Offer.objects.get(name=self.offer_contract_secondary.name)

        # Create Leads
        self.lead = Lead.objects.create(
            campaign=self.campaign,
            offer=self.offer,
            data={'email': 'test@gmail.com'})

        Lead.objects.create(
            campaign=self.campaign,
            offer=self.offer_secondary,
            data={'email': 'notha_test@msn.net'}
        )

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        # Misc
        self.buyer_url = '/api/buyers/'
        self.partner_url = '/api/partners/'
        self.contract_relation_url = '/api/contract-relations/'
        self.channel_url = '/api/channels/'
        self.campaign_url = '/api/campaigns/'
        self.caps_calendar_url = '/api/caps-calendar/'
        self.group_api_url = '/api/pricing-tier-groups/'
        self.tier_api_url = '/api/pricing-tiers/'
        self.update_partner_contract_status_url = '/api/update-status/partners/'
        self.archived_contracts_url = '/api/archived-contracts/partners/'
        self.update_alternate_id_status_url = '/api/update-alternate-id-status/'
        self.campaign_by_partner_contract_url = '/api/campaign-by-partner-contract/'

    def test_contract_relation_caps(self):
        """
        Test Caps stays same after save
        """
        # Check for Caps on Partner Contract
        self.assertIsInstance(self.partner_contract.caps, Caps)

        # Save and check caps again
        caps_pk = self.partner_contract.caps.pk
        self.partner_contract.name = 'Went through caps test!'
        self.partner_contract.save()

        self.assertEqual(caps_pk, self.partner_contract.caps.pk)

    def test_campaign_code_generation(self):
        """
        Test generation of campaign code
        """
        campaign_data = {
            'contract': self.partner_contract.pk,
            'name': 'Operation Quarantine Cooking'
        }
        campaign_create_response = self.c.post(self.campaign_url,
                                               data=campaign_data)
        campaign = Campaign.objects.last()
        self.assertEqual(
            campaign_create_response.json().get('code'),
            campaign.code
        )

    def test_partner_contract_alternate_ids(self):
        """
        Test Creation of Partner Contract post_save Alternate ID creation
        """
        data = {
            'client': self.client.pk,
            'name': 'Tertiary Partner Contract',
            'vertical': self.vertical.name
        }
        partner_contract_response = self.c.post(self.partner_url, data=data)
        partner_contract = PartnerContract.objects.last()
        self.assertEqual(
            len(partner_contract.campaigncodealternateid_set.all()),
            20
        )

        alternate_id = partner_contract.campaigncodealternateid_set.last()
        self.assertTrue(alternate_id.enabled)
        data = {
            'alternate_id': alternate_id.pk,
            'enabled': False
        }
        alternate_id_update_response = self.c.post(
            self.update_alternate_id_status_url, data)
        alternate_id.refresh_from_db()
        self.assertFalse(alternate_id.enabled)

    def test_caps_before_limit(self):
        partner_contract_url = '{}{}/'.format(self.partner_url, self.partner_contract.pk)
        response = self.c.get(partner_contract_url)
        self.assertFalse(response.json()['caps']['month_caps'])
        self.assertFalse(response.json()['caps']['day_caps'])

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

        # is_capped for partner contract
        self.assertFalse(self.partner_contract.is_capped(date=self.day_date)[0])

    def test_caps_after_limit(self):
        self.partner_contract.caps = self.caps
        self.partner_contract.save()
        self.create_leads()

        # month_cap_is_capped
        self.assertEqual(self.partner_contract.month_cap_is_capped(
            self.month_date.date())[0], True)
        # day_cap_is_capped
        self.assertEqual(self.partner_contract.day_cap_is_capped(
            self.day_date.date())[0], True)
        # month_cap_leads_count
        self.assertEqual(self.partner_contract.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date)), 10)
        # day_cap_leads_count
        self.assertEqual(self.partner_contract.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date)), 10)
        # month_cap_leads_sold_count
        self.assertEqual(self.partner_contract.month_cap_leads_sold_count(
            MonthCap.objects.get(date=self.month_date.date())), 10)
        # day_cap_leads_sold_count
        self.assertEqual(self.partner_contract.day_cap_leads_sold_count(
            DayCap.objects.get(date=self.day_date.date())), 10)
        # sold_leads_count_by_month_queryset
        self.assertEqual(
            self.partner_contract.sold_leads_by_month_queryset(
                1, self.month_date)[0]['sold'], 10)
        # sold_leads_count_by_day_queryset
        self.assertEqual(
            self.partner_contract.sold_leads_by_day_queryset(
                1, self.day_date)[0]['sold'], 10)

        # is_capped for partner contract
        self.assertTrue(self.partner_contract.is_capped(date=self.day_date)[0])

    def test_partner_caps_calendar_creation(self):
        """
        Test Creation Of Buyer Contract Caps Calendar to make sure caps, suppressions,
        is_capped,  and leads all return correct values for month and day
        """
        # Add Caps to partner contract
        self.partner_contract.caps = self.caps
        self.partner_contract.save()
        self.create_leads()

        caps_calendar_response = self.c.get(
            '/api/caps-calendar/partners/{}/'.format(self.partner_contract.pk), data={
                'date': self.day_date.date().strftime('%Y-%m-%d')
            })

        calendar = caps_calendar_response.json()

        month_date = self.month_date.date()
        day_date = self.day_date.date()

        for month in calendar['month_caps']:
            if month['date'] == month_date.strftime('%Y-%m-%d'):
                month_cap_pk = MonthCap.objects.get(date=month['date']).pk
                self.assertEqual(month_cap_pk, month['id'])
                month_limit = month['limit']
                month_leads = month['sold']
                month_is_capped = month['is_capped']

        for day in calendar['day_caps']:
            if day['date'] == day_date.strftime('%Y-%m-%d'):
                day_cap_pk = DayCap.objects.get(date=day['date']).pk
                self.assertEqual(day_cap_pk, day['id'])
                day_limit = day['limit']
                day_leads = day['sold']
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

    def test_partner_contract_in_channel(self):
        # Create Channels
        channel = Channel.objects.create(name="My Channel")

        partner_contract_url = '{}{}/'.format(self.partner_url, self.partner_contract.pk)
        partner_response_before_update = self.c.get(partner_contract_url)

        # Test that no channels exist yet
        self.assertFalse(partner_response_before_update.json().get('channel'))

        # Add channels via api
        self.c.patch(
            partner_contract_url,
            content_type='application/json',
            data={'channel': channel.pk}
        )
        buyer_response_after_update = self.c.get(partner_contract_url)

        # Test that channels exist
        self.assertEqual(buyer_response_after_update.json().get('channel'), channel.pk)

        # Test that descendant partner contract cannot add channel if anscestor has one
        # Create descendant partner contract
        desc_pc = PartnerContract.objects.create(
            client=self.client, name='child pc',
            parent=self.partner_contract, vertical=self.vertical)

        # get partner contract data for patch request
        desc_partner_contract_url = '{}{}/'.format(self.partner_url, desc_pc.pk)

        desc_partner_contract_get_response = self.c.get(desc_partner_contract_url)
        desc_partner_contract_data = desc_partner_contract_get_response.json()
        desc_partner_contract_data.update({
            'id': desc_pc.pk,
            'channel': channel.pk
        })

        # Patch partner contract with channel
        desc_partner_contract_patch_response = self.c.patch(
            desc_partner_contract_url, content_type='application/json', data=desc_partner_contract_data)

        # Assert that it isn't allowed
        self.assertEqual(desc_partner_contract_patch_response.status_code, 409)

    def test_partner_channel_api(self):
        partner_contract_url = '{}{}/'.format(self.partner_url, self.partner_contract.pk)
        channel = Channel.objects.create(name="My Channel")

        self.c.patch(
            partner_contract_url,
            content_type='application/json',
            data={'channel': channel.pk})
        partner_response = self.c.get(partner_contract_url)

        self.assertEqual(partner_response.json().get('channel'), channel.pk)

    def test_channel_api(self):
        channel_data = {'name': 'test channel'}
        self.c.post(self.channel_url, channel_data)
        channel_response = self.c.get(self.channel_url)

        self.assertEqual(channel_response.json()[0].get('name'), 'test channel')

    def test_pricing_tier_api(self):
        # Check that nothing exists yet
        group_response = self.c.get(self.group_api_url)
        self.assertFalse(group_response.json())

        tier_response = self.c.get(self.tier_api_url)
        self.assertFalse(tier_response.json())

        # Create Pricing Tier Group and Tiers
        group_data = {'name': 'test pricing tier'}
        group_creation_response = self.c.post(self.group_api_url, data=group_data)
        group_data.update({'id': PricingTierGroup.objects.last().id, 'pricingtier_set': []})
        self.assertEqual(group_creation_response.json(), group_data)

        tier_data = {'lower_bound': '0.00',
                     'upper_bound': '10.99',
                     'payout': '2.50',
                     'pricing_tier_group': PricingTierGroup.objects.last().id}
        tier_creation_response = self.c.post(self.tier_api_url, data=tier_data)
        tier_data.update({'id': PricingTier.objects.last().id})
        self.assertEqual(tier_creation_response.json(), tier_data)

        # Get request to check if they exist now
        group_data.get('pricingtier_set').append(tier_data)
        group_response_post_creation = self.c.get(self.group_api_url)
        self.assertEqual([group_data], group_response_post_creation.json())

        tier_response_post_creation = self.c.get(self.tier_api_url)
        self.assertEqual([tier_data], tier_response_post_creation.json())

    def test_pricing_tier_exceptions(self):
        tier_group = PricingTierGroup.objects.create(name='my tier')
        PricingTier.objects.create(pricing_tier_group=tier_group,
                                   lower_bound=Decimal(0),
                                   upper_bound=Decimal(9.99),
                                   payout=5)

        try:
            self.create_pricing_tiers(5, 15, tier_group)
        except UniquePricingTierException as e:
            self.assertEqual(e.status_code, 409)

        try:
            self.create_pricing_tiers(15, 10, tier_group)
        except PricingTierLowerBoundException as e:
            self.assertEqual(e.status_code, 409)

    def test_update_partner_contract_status(self):
        # Assert that there are no archived contracts currently
        archived_response = self.c.get(self.archived_contracts_url)
        self.assertFalse(archived_response.json())

        # Set both partner contracts to archived (send pks in a list)
        status = contract_constants.STATUS_ARCHIVED
        status_data = {
            'contracts': [self.partner_contract.pk, self.partner_contract_secondary.pk],
            'status': status
        }
        partner_contract_status_response = self.c.post(self.update_partner_contract_status_url, data=status_data)

        archived_contracts = self.c.get(self.archived_contracts_url)
        self.assertEqual(partner_contract_status_response.json(), archived_contracts.json())

    def test_partner_contract_response(self):
        url = '{}{}/'.format(self.partner_url, self.partner_contract.pk)
        datetime_format = '%Y-%m-%dT%H:%M:%S.%fZ'
        partner_response = self.c.get(url)
        expected = {'id': self.partner_contract.pk, 'client_data': {'id': self.partner_contract.client.pk,
                                                                    'name': 'Regular Client', 'slug': 'regular'},
                    'caps': {'id': self.partner_contract.caps.pk, 'month_caps': [], 'day_caps': []}, 'children': [],
                    'campaigns': [campaign.pk for campaign in self.partner_contract.campaign_set.all()],
                    'ancestors': [],
                    'billing_id': None,
                    'alternate_ids': [{'id': code.id,
                                       'random_id': code.random_id,
                                       'enabled': code.enabled,
                                       'contract': code.contract.pk
                                       } for code in self.partner_contract.campaigncodealternateid_set.order_by('id')],
                    'created_at': self.partner_contract.created_at.strftime(datetime_format),
                    'updated_at': self.partner_contract.updated_at.strftime(datetime_format),
                    'status': self.partner_contract.status, 'activate_at': self.partner_contract.activate_at,
                    'name': self.partner_contract.name, 'ping_back_url': self.partner_contract.ping_back_url,
                    'minimum_rpl': self.partner_contract.minimum_rpl,
                    'warm_call_transfer': self.partner_contract.warm_call_transfer,
                    'client': self.partner_contract.client.pk, 'parent': self.partner_contract.parent,
                    'channel': self.partner_contract.channel, 'tags': list(self.partner_contract.tags.all()),
                    'preprocessor': None,
                    'pricing_tier_group': self.partner_contract.pricing_tier_group,
                    'response_parser': None,
                    'inherited_tags': list(self.partner_contract.inherited_tags),
                    'watched_by': [],
                    'form': self.partner_contract.form.pk,
                    'revenue_method': self.partner_contract.revenue_method,
                    'vertical': self.vertical.pk,
                    'notes': self.partner_contract.notes,
                    'inherited_notes': []}

        self.assertDictEqual(partner_response.json(), expected)

    def test_campaign_by_partner_contract_endpoint(self):
        data = {'partner_contract': self.partner_contract.pk}
        expected_response = partner_serializers.CampaignSerializer(
            self.partner_contract.campaign_set.all(), many=True).data
        response = self.c.post(self.campaign_by_partner_contract_url, data=data)

        self.assertEqual(response.json(), expected_response)

    def create_leads(self):
        for i in range(1, 5):
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer,
                data={'email': 'test_lead_secondary_{}@gmail.com'.format(i)})
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_secondary,
                data={'email': 'test_lead_{}@gmail.com'.format(i)}
            )

        for lead in Lead.objects.filter(campaign=self.campaign):
            lead.created_at = self.day_date
            lead.sold_at = self.day_date
            lead.save()

    def create_pricing_tiers(self, lower, upper, tier_group):
        return PricingTier.objects.create(pricing_tier_group=tier_group,
                                          lower_bound=Decimal(lower),
                                          upper_bound=Decimal(upper),
                                          payout=5)
