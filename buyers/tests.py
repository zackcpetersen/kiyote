from datetime import datetime
from decimal import Decimal

import pytz
from django_elasticsearch_dsl.management.commands.search_index import Command
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers import exceptions as buyer_exceptions
from buyers.documents import BuyerContractDocument
from buyers.models import BuyerContract, BuyerGroup, Offer, \
    OfferContract, Portal
from caps.models import MonthCap, DayCap, Caps
from clients.models import Client as ClientModel
from contracts.api import serializers as contract_serializers
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.models import ContractRelation, Vertical
from deliveries.models import BuyerDelivery, BaseDelivery
from forms import constants as form_constants
from forms import exceptions as form_exceptions
from forms.models import BaseOption, BaseOptionField, BaseTextField, Option, OptionField, TextField
from leads.models import Lead
from locations import constants as location_constants
from locations.models import Location
from neutron.test_utils import MockResponse
from partners.models import Campaign, Channel, PartnerContract, PricingTier, \
    PricingTierGroup
from products.models.core_models import Brand, Product, ProductGroup

# LEAVE IMPORTS EVEN THOUGH THEY APPEAR TO NOT BE USED
from deliveries.types import HttpPostDelivery, MockHttpPostDelivery
from buyers.response_parsers import *


class BuyerContractTests(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None
        # Create Clients
        self.client = ClientModel.objects.create(
            name='Regular Client', slug='regular')

        # Create Buyer Group
        self.buyer_group = BuyerGroup.objects.create(name='National Gyms')

        # Create pricing tiers
        self.tier_group = PricingTierGroup.objects.create(name='My Prices')
        PricingTier.objects.create(
            pricing_tier_group=self.tier_group,
            lower_bound=Decimal(0.0),
            upper_bound=Decimal(9.99),
            payout=Decimal(2.5)
        )
        PricingTier.objects.create(
            pricing_tier_group=self.tier_group,
            lower_bound=Decimal(10.0),
            upper_bound=Decimal(19.99),
            payout=Decimal(5.0)
        )

        # Create custom pricing tier
        self.custom_tier = PricingTierGroup.objects.create(name='Custom Tier')
        PricingTier.objects.create(
            pricing_tier_group=self.custom_tier,
            lower_bound=Decimal(100.0),
            upper_bound=Decimal(124.99),
            payout=Decimal(24.99)
        )
        PricingTier.objects.create(
            pricing_tier_group=self.custom_tier,
            lower_bound=Decimal(125.0),
            upper_bound=Decimal(149.99),
            payout=Decimal(50.0)
        )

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
            vertical=self.vertical,
        )
        self.buyer_contract_tertiary = BuyerContract.objects.create(
            client=self.client,
            name='Military Press',
            vertical=self.vertical
        )
        self.no_geo_inherit_contract = BuyerContract.objects.create(
            client=self.client,
            name='No Inherit',
            vertical=self.vertical,
            inherit_geos=False
        )

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client,
            name='PC Main',
            pricing_tier_group=self.tier_group,
            vertical=self.vertical,
            minimum_rpl=Decimal(15)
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
            name='Operation Quarantine Get-Swole',
            code='get-swole')

        # Create Product
        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')
        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, created_at=datetime.now(), updated_at=datetime.now())
        self.product = Product.objects.create(name='Quarantine Muscle Egg',
                                              short_description='testing',
                                              product_group=self.product_group)
        self.product_secondary = Product.objects.create(
            name='Secondary Product', short_description='testing',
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
            offer_data={'product_id': self.product_secondary.id})

        self.offer = Offer.objects.get(name=self.offer_contract.name)
        self.offer_secondary = Offer.objects.get(name=self.offer_contract_secondary.name)

        # Create OfferContracts
        self.offer_contract_1 = OfferContract.objects.create(client=self.client,
                                                             name='Sister OfferContract 1',
                                                             parent=self.buyer_contract,
                                                             offer_data={'product_id': self.product.id})
        self.offer_contract_2 = OfferContract.objects.create(client=self.client,
                                                             name='Sister OfferContract 2',
                                                             parent=self.buyer_contract,
                                                             offer_data={'product_id': self.product.id})
        self.offer_contract_3 = OfferContract.objects.create(client=self.client,
                                                             name='Sister OfferContract 3',
                                                             parent=self.buyer_contract,
                                                             offer_data={'product_id': self.product.id})

        # Create Offers
        self.offer_1 = Offer.objects.get(name=self.offer_contract_1.name)
        self.offer_2 = Offer.objects.get(name=self.offer_contract_2.name)
        self.offer_3 = Offer.objects.get(name=self.offer_contract_3.name)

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

        self.portal = Portal.objects.create(
            name='Nether Portal',
            base_url='https://minecraft.com/{offer_id}'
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
        self.buyer_group_url = '/api/buyer-groups/'
        self.partner_url = '/api/partners/'
        self.contract_relation_url = '/api/contract-relations/'
        self.channel_url = '/api/channels/'
        self.caps_calendar_url = '/api/caps-calendar/'
        self.group_api_url = '/api/pricing-tier-groups/'
        self.tier_api_url = '/api/pricing-tiers/'
        self.update_buyer_contract_status_url = '/api/update-status/buyers/'
        self.archived_contracts_url = '/api/archived-contracts/buyers/'
        self.fpi_url = '/api/fpi-download/'
        self.offer_contract_url = '/api/offer-contracts/'
        self.offer_url_url = '/api/offer-urls/'

    def test_contract_relation_caps(self):
        """
        Test Caps stays same after save
        """
        # Check for Caps on Buyer Contract
        self.assertIsInstance(self.buyer_contract.caps, Caps)

        # Save and check caps again
        caps_pk = self.buyer_contract.caps.pk
        self.buyer_contract.name = 'Went through caps test!'
        self.buyer_contract.save()

        self.assertEqual(caps_pk, self.buyer_contract.caps.pk)

    def test_buyer_group_api(self):
        group_name = 'My First Buyer Group'
        data = {'name': group_name}
        bg_response = self.c.post(self.buyer_group_url, data=data)

        my_bg = BuyerGroup.objects.get(name=group_name)
        assert_data = {
            'id': my_bg.id,
            'name': my_bg.name
        }
        self.assertEqual(bg_response.json(), assert_data)

    def test_check_leads_in_buyer_group(self):
        """
        Test check_leads_in_buyer_group - checks all other leads within buyer contracts in
        the same buyer group and returns True if duplicate is found
        """
        # Test before any leads are created
        email = 'test_lead_1@gmail.com'
        self.assertFalse(self.buyer_contract.check_leads_in_buyer_group(email)[0])
        self.create_leads(datetime.now(tz=pytz.UTC))

        # Test after leads are created and duplicate email is searched
        self.assertTrue(self.buyer_contract.check_leads_in_buyer_group(email)[0])

    def test_is_suppressed(self):
        """
        Test ContractSuppressionMixin.is_suppressed
        """
        self.assertFalse(self.buyer_contract.is_suppressed(self.partner_contract)[0])
        contract_relation_url = '{}{}/'.format(self.contract_relation_url, self.contract_relation.pk)
        response = self.c.get(contract_relation_url, content_type='application/json')
        update_data = response.json()
        update_data.update({'suppressed': True})
        self.c.put(contract_relation_url, content_type='application/json', data=update_data)

        self.assertTrue(self.buyer_contract.is_suppressed(
            self.partner_contract))

    def test_caps_before_limit(self):
        buyer_contract_url = '{}{}/'.format(self.buyer_url, self.buyer_contract.pk)
        response = self.c.get(buyer_contract_url)
        self.assertFalse(response.json()['caps']['month_caps'])
        self.assertFalse(response.json()['caps']['day_caps'])

        # month_cap_is_capped
        self.assertEqual(self.buyer_contract.month_cap_is_capped(
            self.month_date.date())[0], False)
        # day_cap_is_capped
        self.assertEqual(self.buyer_contract.day_cap_is_capped(
            self.day_date.date())[0], False)
        # month_cap_leads_count
        self.assertEqual(self.buyer_contract.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date.date())), 0)
        # day_cap_leads_count
        self.assertEqual(self.buyer_contract.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date.date())), 0)
        # month_cap_leads_sold_count
        self.assertEqual(self.buyer_contract.month_cap_leads_sold_count(
            MonthCap.objects.get(date=self.month_date.date())), 0)
        # day_cap_leads_sold_count
        self.assertEqual(self.buyer_contract.day_cap_leads_sold_count(
            DayCap.objects.get(date=self.day_date.date())), 0)

        # is_capped for buyer contract
        self.assertFalse(self.buyer_contract.is_capped(self.day_date)[0])

    def test_caps_after_limit(self):
        self.buyer_contract.caps = self.caps
        self.buyer_contract.save()
        self.create_leads(self.day_date)

        # month_cap_is_capped
        self.assertTrue(self.buyer_contract.month_cap_is_capped(
            self.month_date.date())[0])
        # day_cap_is_capped
        self.assertTrue(self.buyer_contract.day_cap_is_capped(
            self.day_date.date())[0])
        # month_cap_leads_count
        self.assertEqual(self.buyer_contract.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date)), 5)
        # day_cap_leads_count
        self.assertEqual(self.buyer_contract.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date)), 5)
        # month_cap_leads_sold_count
        self.assertEqual(self.buyer_contract.month_cap_leads_sold_count(
            MonthCap.objects.get(date=self.month_date.date())), 5)
        # day_cap_leads_sold_count
        self.assertEqual(self.buyer_contract.day_cap_leads_sold_count(
            DayCap.objects.get(date=self.day_date.date())), 5)
        # sold_leads_count_by_month_queryset
        self.assertEqual(
            self.buyer_contract.sold_leads_by_month_queryset(
                1, self.month_date)[0]['sold'], 5)
        # sold_leads_count_by_day_queryset
        self.assertEqual(
            self.buyer_contract.sold_leads_by_day_queryset(
                1, self.day_date)[0]['sold'], 5)

        # is_capped for buyer contract
        self.assertTrue(self.buyer_contract.is_capped(date=self.day_date)[0])

        # Test api endpoint
        buyer_contract_url = '{}{}/'.format(self.buyer_url, self.buyer_contract.pk)
        response = self.c.get(buyer_contract_url)
        self.assertTrue(response.json()['caps']['month_caps'])
        self.assertTrue(response.json()['caps']['day_caps'])

    def test_buyer_caps_calendar_creation(self):
        """
        Test Creation Of Buyer Contract Caps Calendar to make sure caps, suppressions,
        is_capped,  and leads all return correct values for month and day
        """

        # Add Caps to buyer contract
        self.buyer_contract.caps = self.caps
        self.buyer_contract.save()
        self.create_leads(self.day_date)

        caps_calendar_response = self.c.get('/api/caps-calendar/buyers/{}/'.format(
            self.buyer_contract.pk), data={
            'date': self.day_date.date().strftime('%Y-%m-%d')
        })

        calendar = caps_calendar_response.json()

        month_date = self.month_date.date()
        day_date = self.day_date.date()

        for month in calendar['month_caps']:
            if month['date'] == month_date.strftime('%Y-%m-%d'):
                month_cap_pk = self.month_cap.pk
                self.assertEqual(month_cap_pk, month['id'])
                month_limit = month['limit']
                month_leads = month['sold']
                month_is_capped = month['is_capped']

        for day in calendar['day_caps']:
            if day['date'] == day_date.strftime('%Y-%m-%d'):
                day_cap_pk = self.day_cap.pk
                self.assertEqual(day_cap_pk, day['id'])
                day_limit = day['limit']
                day_leads = day['sold']
                day_is_capped = day['is_capped']

        # test month_cap_is_capped & day_cap_is_capped vs caps calendar
        self.assertEqual(self.buyer_contract.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(self.buyer_contract.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(self.buyer_contract.month_cap_leads_sold_count(
            self.month_cap), month_leads)
        self.assertEqual(self.buyer_contract.day_cap_leads_sold_count(
            self.day_cap), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(self.buyer_contract.caps.monthcap_set.get(
            date=month_date).limit, month_limit)
        self.assertEqual(self.buyer_contract.caps.daycap_set.get(
            date=day_date).limit, day_limit)

    def test_offer_contract_caps_calendar_creation(self):
        """
        Test Creation Of Offer Contract Caps Calendar to make sure caps, suppressions,
        is_capped,  and leads all return correct values for month and day
        """

        caps = Caps.objects.create()
        month_cap = MonthCap.objects.create(
            parent=caps,
            date=self.month_date.date(),
            limit=5
        )
        day_cap = DayCap.objects.create(
            parent=caps,
            date=self.day_date.date(),
            limit=5
        )

        # Add Caps to buyer contract
        self.offer_contract.caps = caps
        self.offer_contract.save()
        self.create_leads(self.day_date)

        caps_calendar_response = self.c.get('/api/caps-calendar/offer-contracts/{}/'.format(
            self.offer_contract.pk), data={
            'date': self.day_date.date().strftime('%Y-%m-%d')
        })

        calendar = caps_calendar_response.json()

        month_date = self.month_date.date()
        day_date = self.day_date.date()

        for month in calendar['month_caps']:
            if month['date'] == month_date.strftime('%Y-%m-%d'):
                month_cap_pk = month_cap.pk
                self.assertEqual(month_cap_pk, month['id'])
                month_limit = month['limit']
                month_leads = month['sold']
                month_is_capped = month['is_capped']

        for day in calendar['day_caps']:
            if day['date'] == day_date.strftime('%Y-%m-%d'):
                day_cap_pk = day_cap.pk
                self.assertEqual(day_cap_pk, day['id'])
                day_limit = day['limit']
                day_leads = day['sold']
                day_is_capped = day['is_capped']

        # test month_cap_is_capped & day_cap_is_capped vs caps calendar
        self.assertEqual(self.offer_contract.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(self.offer_contract.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(self.offer_contract.month_cap_leads_sold_count(
            self.offer_contract.caps.monthcap_set.get(
                date=month_date)), month_leads)
        self.assertEqual(self.offer_contract.day_cap_leads_sold_count(
            self.offer_contract.caps.daycap_set.get(
                date=day_date)), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(self.offer_contract.caps.monthcap_set.get(
            date=month_date).limit, month_limit)
        self.assertEqual(self.offer_contract.caps.daycap_set.get(
            date=day_date).limit, day_limit)

    def create_leads(self, date):
        for i in range(1, 5):
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer,
                data={'lead_data': {'email': 'test_lead_secondary_{}@gmail.com'.format(i)}})
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_secondary,
                data={'lead_data': {'email': 'test_lead_{}@gmail.com'.format(i)}})

        for lead in Lead.objects.filter(campaign=self.campaign):
            lead.created_at = date
            lead.sold_at = date
            lead.save()

    def test_partner_channel_api(self):
        # Create Channels
        channel = Channel.objects.create(name="My Channel")

        buyer_contract_url = '{}{}/'.format(self.buyer_url, self.buyer_contract_secondary.pk)
        buyer_response_before_update = self.c.get(buyer_contract_url)

        # Test that no channels exist yet
        self.assertEqual(buyer_response_before_update.json().get('channels'), [])

        # Add channels via api
        self.c.patch(
            buyer_contract_url,
            content_type='application/json',
            data={'channels': [channel.pk]}
        )
        buyer_response_after_update = self.c.get(buyer_contract_url)

        # Test that channels exist
        self.assertEqual(buyer_response_after_update.json().get('channels'), [channel.pk])

    def test_check_channels(self):
        channel = Channel.objects.create(name='My Other Channel')
        self.buyer_contract.channels.add(channel)
        self.partner_contract.channel = channel
        self.partner_contract.save()

        # Testing Check channels from is_vendable
        buyer_contract_channel_partner_contract_channel = self.buyer_contract.check_channels(
            self.partner_contract)[0]

        buyer_contract_channel_partner_contract_no_channel = self.buyer_contract.check_channels(
            self.partner_contract_secondary)[0]

        buyer_contract_no_channel_partner_contract_channel = self.buyer_contract_secondary.check_channels(
            self.partner_contract)[0]

        buyer_contract_no_channel_partner_contract_no_channel = self.buyer_contract_secondary.check_channels(
            self.partner_contract_secondary)[0]

        self.assertTrue(buyer_contract_channel_partner_contract_channel)
        self.assertFalse(buyer_contract_channel_partner_contract_no_channel)
        self.assertFalse(buyer_contract_no_channel_partner_contract_channel)
        self.assertFalse(buyer_contract_no_channel_partner_contract_no_channel)

        # check receiver in buyers/mixins to make sure we can't create dupe channel in contract family
        self.buyer_contract_child = BuyerContract.objects.create(
            client=self.client,
            name='Online Fitness',
            rpl=Decimal(10.0),
            parent=self.buyer_contract,
            vertical=self.vertical
        )
        with self.assertRaises(buyer_exceptions.BuyerChannelNotAllowedException):
            self.buyer_contract_child.channel = channel
            self.buyer_contract_child.save()

    def test_buyer_contract_form(self):
        base_field = BaseTextField.objects.create(
            name='phone1', label='Phone 1', type='text')
        # create duplicate text field
        text_field = TextField.objects.create(
            form=self.buyer_contract_tertiary.form, label='Phone', mapping='phone1', order=0, base_field=base_field)
        self.buyer_contract_tertiary.name = 'updated name'
        self.buyer_contract_tertiary.parent = self.buyer_contract_secondary
        self.buyer_contract_tertiary.save()

        # assert duplicate field exception gets raised
        with self.assertRaises(contract_exceptions.ContractDuplicateFieldException):
            TextField.objects.create(
                form=self.buyer_contract_tertiary.form, label='Phone', mapping='phone1', order=0, base_field=base_field)

        # Create lead with phone number for search form is valid check
        lead = Lead.objects.create(campaign=self.campaign, offer=self.offer, data={'phone1': '4804206969'})
        valid, exceptions = self.buyer_contract_tertiary.search_form_is_valid(lead.data)
        self.assertTrue(valid)

        # test scrub form is valid
        valid, exceptions = self.offer_contract.scrub_form_is_valid(lead.data)
        self.assertTrue(valid)

        self.buyer_contract_tertiary.parent = None
        self.buyer_contract_tertiary.save()

    def test_update_buyer_contract_status(self):
        # Assert that there are no archived contracts currently
        archived_response = self.c.get(self.archived_contracts_url)
        self.assertFalse(archived_response.json())

        # Set both buyer contracts to archived (send pks in a list)
        status = contract_constants.STATUS_ARCHIVED
        status_data = {
            'contracts': [self.buyer_contract.pk, self.buyer_contract_secondary.pk],
            'status': status
        }
        buyer_contract_status_response = self.c.post(self.update_buyer_contract_status_url, data=status_data)

        archived_contracts = self.c.get(self.archived_contracts_url)
        self.assertEqual(buyer_contract_status_response.json(), archived_contracts.json())

    def test_no_child_buyer_groups(self):
        # Create child buyer contract
        child_contract = BuyerContract.objects.create(client=self.client,
                                                      name='Child Contract',
                                                      parent=self.buyer_contract,
                                                      vertical=self.vertical)
        self.assertFalse(child_contract.buyer_group)

        child_bg = BuyerGroup.objects.create(name='Child Buyer Group')
        with self.assertRaises(buyer_exceptions.NoChildBuyerGroupAllowedException):
            child_contract.buyer_group = child_bg
            child_contract.save()

    def test_remove_bg_descendants(self):
        child_bg = BuyerGroup.objects.create(name='Child Bg')
        parent_contract = BuyerContract.objects.create(client=self.client,
                                                       name='parent contract',
                                                       vertical=self.vertical)
        for i in range(3):
            BuyerContract.objects.create(
                client=self.client,
                name='contract-{}'.format(i),
                buyer_group=child_bg,
                parent=parent_contract,
                vertical=self.vertical
            )

        for contract in parent_contract.children.all():
            self.assertEqual(child_bg, contract.buyer_group)

        parent_bg = BuyerGroup.objects.create(name='Parent Bg')
        parent_contract.buyer_group = parent_bg
        parent_contract.save()

        for contract in parent_contract.children.all():
            self.assertFalse(contract.buyer_group)

    def test_ancestor_buyer_group(self):
        child_contract = BuyerContract.objects.create(client=self.client,
                                                      name='Child Contract',
                                                      parent=self.buyer_contract,
                                                      vertical=self.vertical)
        self.assertEqual(child_contract.ancestor_buyer_group.buyer_group,
                         self.buyer_group)

    def test_ancestor_buyer_group_serializer(self):
        child_contract = BuyerContract.objects.create(client=self.client,
                                                      name='Child Contract',
                                                      parent=self.buyer_contract,
                                                      vertical=self.vertical)
        buyer_api_url = '{}{}/'.format(self.buyer_url, child_contract.pk)
        response = self.c.get(buyer_api_url)

        data = {
            'contract': child_contract.parent.pk,
            'buyer_group': child_contract.parent.buyer_group.pk,
            'buyer_group_name': child_contract.parent.buyer_group.name
        }

        self.assertEqual(response.json().get('ancestor_buyer_group'), data)

    def test_descendant_buyer_group_serializer(self):
        buyer_group = BuyerGroup.objects.create(name='Child Buyer Group')
        parent_contract = BuyerContract.objects.create(client=self.client,
                                                       name='Parent Contract',
                                                       vertical=self.vertical)
        child_contract = BuyerContract.objects.create(client=self.client,
                                                      name='Child Contract',
                                                      parent=parent_contract,
                                                      buyer_group=buyer_group,
                                                      vertical=self.vertical)
        self.buyer_contract.parent = parent_contract
        self.buyer_contract.save()

        buyer_api_url = '{}{}/'.format(self.buyer_url, parent_contract.pk)
        response = self.c.get(buyer_api_url)

        data = [
            {
                'contract': child_contract.pk,
                'buyer_group': child_contract.buyer_group.pk,
                'buyer_group_name': child_contract.buyer_group.name
            },
            {
                'contract': self.buyer_contract.pk,
                'buyer_group': self.buyer_contract.buyer_group.pk,
                'buyer_group_name': self.buyer_contract.buyer_group.name
            }
        ]

        assert_data = response.json().get('descendant_buyer_groups')

        self.buyer_contract.parent = None
        self.buyer_contract.save()

        self.assertEqual(assert_data, data)

    def test_descendants_property(self):
        grandparent_contract = self.buyer_contract
        parent_contract = BuyerContract.objects.create(client=self.client,
                                                       name='Parent Contract',
                                                       parent=grandparent_contract,
                                                       vertical=self.vertical)
        child_contract = BuyerContract.objects.create(client=self.client,
                                                      name='Child Contract',
                                                      parent=parent_contract,
                                                      vertical=self.vertical)

        pk_list = [parent_contract.pk, child_contract.pk]

        self.assertEqual(list(grandparent_contract.descendants), pk_list)

    def test_fpi(self):
        # TODO this doesn't test for descendant data in FPI
        offer_contract = self.buyer_contract.offer_contracts.first()
        self.update_contract_status(self.buyer_contract, contract_constants.STATUS_ACTIVE)
        self.update_contract_status(offer_contract, contract_constants.STATUS_ACTIVE)

        # Add form fields to buyer and offer contracts
        buyer_contract_form = self.buyer_contract.form
        offer_contract_form = offer_contract.form
        base_text_first_name = BaseTextField.objects.create(
            name='first', label='first', type=form_constants.FIELD_TYPE_TEXT)
        TextField.clone_base_field(
            form=buyer_contract_form, order=1, base_field=base_text_first_name)
        base_text_last_name = BaseTextField.objects.create(
            name='last', label='last', type=form_constants.FIELD_TYPE_TEXT)
        TextField.clone_base_field(
            form=buyer_contract_form, order=2, base_field=base_text_last_name)
        base_text_bio = BaseTextField.objects.create(
            name='bio', label='bio', type=form_constants.FIELD_TYPE_TEXT)
        TextField.clone_base_field(
            form=offer_contract_form, order=3, base_field=base_text_bio)
        base_option_hs_grad_year = BaseOptionField.objects.create(
            name='hs_grad_year', label='HS Grad Year', type=form_constants.FIELD_TYPE_SELECT)
        option_filed_hs_grad_year = OptionField.clone_base_field(
            form=buyer_contract_form, order=4, base_field=base_option_hs_grad_year,
            weight=base_option_hs_grad_year.weight)
        base_option_2000 = BaseOption.objects.create(
            field=base_option_hs_grad_year, label='2000', value='2000')
        base_option_2001 = BaseOption.objects.create(
            field=base_option_hs_grad_year, label='2001', value='2001')
        Option.clone_base_option(
            field=option_filed_hs_grad_year, order=3, base_option=base_option_2000,
            score=option_filed_hs_grad_year.weight)
        Option.clone_base_option(
            field=option_filed_hs_grad_year, order=3, base_option=base_option_2001,
            score=option_filed_hs_grad_year.weight)

        # add locations to buyer and offer contract
        location_ut = Location.objects.create(
            name='Utah', code='ut', scope=location_constants.SCOPE_REGION)
        location_90210 = Location.objects.create(
            name='90210', code='90210', scope=location_constants.SCOPE_POSTAL_CODE)
        self.buyer_contract.geo.locations.add(location_ut)
        offer_contract.geo.locations.add(location_90210)

        response = self.c.get(self.fpi_url, data={'contract': self.buyer_contract.id})

        buyer_contract_field_count = self.buyer_contract.form.fields.count()
        offer_contract_field_count = offer_contract.form.fields.count()
        first_offer = response.json()[0]
        self.assertEqual(len(first_offer['buyer_contract_fields']), buyer_contract_field_count)
        self.assertEqual(len(first_offer['offer_contract_fields']), offer_contract_field_count)

        active_offer_contracts = self.count_active_offer_contracts(self.buyer_contract)
        self.assertEqual(len(first_offer['offer_contracts']), active_offer_contracts)

        self.assertEqual(first_offer['buyer_contract_locations'][0], location_ut.code)
        self.assertEqual(first_offer['offer_contracts'][0]['locations'][0], location_90210.code)

        # Mess with contract statuses, should change what offer contracts show
        self.update_contract_status(self.buyer_contract, contract_constants.STATUS_PAUSED)

        response = self.c.get(self.fpi_url, data={'contract': self.buyer_contract.id})
        active_offer_contracts = self.count_active_offer_contracts(self.buyer_contract)
        self.assertEqual(len(response.json()[0]['offer_contracts']), active_offer_contracts)

    def test_sparkroom(self):
        base_sparkroom_delivery = BaseDelivery.objects.create(
            target='https://leadiq.sparkroom.com/Sparkroom/postLead',
            type='MockHttpPostDelivery',
        )
        sparkroom_delivery = BuyerDelivery.objects.create(
            base_delivery=base_sparkroom_delivery,
            buyer_contract=self.buyer_contract_secondary,
            response_parser='Sparkroom')
        delivery = eval(sparkroom_delivery.base_delivery.type)(lead_data={}, delivery=sparkroom_delivery)
        delivery = delivery.deliver(response=MockResponse(buyer_constants.SPARKROOM_EXAMPLE_RESPONSE))
        actual = delivery.parsed_response
        expected = {'RESULT': 'REJECT',
                    'STATUS_CODE': 'SR-502',
                    'MESSAGE': 'Format of phone number [55512345689] is invalid.'}
        self.assertEqual(actual, expected)

    def test_portal_url_method(self):
        # Check that portal url method works
        portal_url = self.portal.url(self.offer_contract.id)
        portal_expected_name = self.portal.name.format(offer_id=self.offer_contract.id)
        portal_expected_url = self.portal.url(offer_id=self.offer_contract.id)
        self.assertEqual(portal_url, portal_expected_url)
        # Check that offer_urls are returned correctly in OfferContractSerializer
        response = self.c.get('{}{}/'.format(self.offer_contract_url, self.offer_contract.id),
                              content_type='application/json')
        offer_contract_expected_urls = [{
            "name": portal_expected_name,
            "base_url": self.portal.base_url,
            "url": portal_expected_url,
            "id": self.portal.id}]
        self.assertEqual(response.json().get('offer_urls'), offer_contract_expected_urls)

    def update_contract_status(self, contract, status):
        contract.status = status
        contract.save()

    def count_active_offer_contracts(self, buyer_contract):
        active_offer_contracts = 0
        for contract in buyer_contract.offer_contracts.all():
            # contract.active is a custom property to check inherited status
            if contract.active:
                active_offer_contracts += 1
        return active_offer_contracts

    def test_inherited_rpl(self):
        expected_rpl = Decimal(17.8)
        parent_contract = BuyerContract.objects.create(client=self.client,
                                                       name='Parent Contract',
                                                       vertical=self.vertical,
                                                       buyer_group=self.buyer_group,
                                                       rpl=expected_rpl)
        child_contract = BuyerContract.objects.create(client=self.client,
                                                      name='Child Contract',
                                                      parent=parent_contract,
                                                      vertical=self.vertical)
        grand_child_contract = BuyerContract.objects.create(client=self.client,
                                                            name='Grand Child Contract',
                                                            parent=child_contract,
                                                            vertical=self.vertical)
        self.assertEqual(child_contract.inherited_rpl, round(parent_contract.rpl, 2))
        self.assertEqual(grand_child_contract.inherited_rpl, round(parent_contract.rpl, 2))

    def test_has_location_database(self):
        code_84102 = '84102'
        code_84116 = '84116'
        code_90210 = '90210'
        location_84102 = Location.objects.create(code=code_84102)
        location_84116 = Location.objects.create(code=code_84116)
        location_90210 = Location.objects.create(code=code_90210)

        self.buyer_contract.geo.locations.add(location_90210)

        child_buyer = BuyerContract.objects.create(
            client=self.client,
            name='Home Workouts',
            vertical=self.vertical,
            parent=self.buyer_contract)
        child_buyer.geo.locations.add(location_84102)

        has_location, exceptions = child_buyer.has_location(code_84102)
        self.assertTrue(has_location)

        child_offer = OfferContract.objects.create(
            client=self.client, name='Secondary Offer',
            parent=child_buyer,
            offer_data={'product_id': self.product_secondary.id})
        child_offer.geo.locations.add(location_84116)

        # test that child buyer has location returns true for location in descendants,
        #  not in current geo or inheritance
        has_location, exceptions = child_buyer.has_location(code_84116)
        self.assertTrue(has_location)
        has_location, exceptions = child_buyer.has_location(code_90210)
        self.assertTrue(has_location)

        # make sure inherit_geos=False is working
        child_buyer.inherit_geos = False
        child_buyer.save()
        has_location, exceptions = child_buyer.has_location(code_90210)
        self.assertFalse(has_location)

        child_offer.inherit_geos = False
        child_offer.save()
        has_location, exceptions = child_offer.has_location(code_84102)
        self.assertFalse(has_location)

        # test that descendant_locations returns descendant offer contract locations also
        has_location, exceptions = self.buyer_contract.has_location(code_84116)
        self.assertTrue(has_location)

        # test that turning off inherit_geos works
        child_buyer.inherit_geos = False
        child_buyer.save()
        has_location, exceptions = child_buyer.has_location(code_90210)
        self.assertFalse(has_location)

    def test_form_scoring(self):
        # assert that minimum score cannot be set on a contract
        # without weighted option fields and options with scores
        with self.assertRaises(buyer_exceptions.MinimumScoreException):
            OfferContract.objects.create(
                client=self.client,
                name='Weighted Tests',
                parent=self.buyer_contract,
                offer_data={'product_id': self.product.id},
                minimum_score=50)

        base_option_field_weighted_1 = BaseOptionField.objects.create(
            type=form_constants.FIELD_TYPE_SELECT,
            weight=.5, name='weighted_option_1',
            multi_select=True,
            label='Weighted Option 1', required=True)
        base_option_field_weighted_2 = BaseOptionField.objects.create(
            type=form_constants.FIELD_TYPE_SELECT,
            weight=.5, name='weighted_option_2',
            label='Weighted Option 2', required=True)
        base_option_field_weighted_3 = BaseOptionField.objects.create(
            type=form_constants.FIELD_TYPE_SELECT,
            weight=.01, name='should\'t get created',
            label='This field will never live')

        base_option_score_25 = BaseOption.objects.create(field=base_option_field_weighted_1,
                                                         label='Score 25', value='score_25', score=25)
        base_option_score_75 = BaseOption.objects.create(field=base_option_field_weighted_1,
                                                         label='Score 75', value='score_75', score=75)
        base_option_score_100 = BaseOption.objects.create(field=base_option_field_weighted_2,
                                                          label='Score 100', value='score_100', score=100)

        # assert that total score for options in a single option field cannot exceed 100
        with self.assertRaises(form_exceptions.OptionScoreException):
            BaseOption.objects.create(field=base_option_field_weighted_1,
                                      label='not gonna make it', value='no_score', score=1)

        # clone base_option_field into new offer contract form
        my_offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Weighted Tests',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id},
            minimum_score=0)
        option_field_weighted_1 = OptionField.clone_base_field(
            my_offer_contract.form, 1,
            base_option_field_weighted_1, weight=base_option_field_weighted_1.weight)
        option_field_weighted_1.required = True
        option_field_weighted_1.save()

        option_field_weighted_2 = OptionField.clone_base_field(
            my_offer_contract.form, 2,
            base_option_field_weighted_2, weight=base_option_field_weighted_2.weight)
        option_field_weighted_2.required = True
        option_field_weighted_2.save()

        # set offercontract score now that it has option fields
        my_offer_contract.minimum_score = 50
        my_offer_contract.save()

        # assert that total weight for a single form cannot exceed 1.00
        with self.assertRaises(form_exceptions.OptionFieldWeightException):
            OptionField.clone_base_field(
                my_offer_contract.form, 3, base_option_field_weighted_3,
                weight=base_option_field_weighted_3.weight)

        # pass data into `passing_form_score` and make sure score is returned correctly
        data = {option_field_weighted_1.base_field_name: '["score_75"]'}
        score_passing, exceptions = my_offer_contract.passing_form_score(data)
        # score should be 37.5 (75 x .5) - minimum is 50, should not pass
        self.assertFalse(score_passing)
        data = {option_field_weighted_1.base_field_name: '["score_75", "score_25"]'}
        score_passing, exceptions = my_offer_contract.passing_form_score(data)
        # updated data to add 25 score bringing the total to 50 ((25 x .5) + 37.5 = 50) - should pass
        self.assertTrue(score_passing)

    def test_buyer_product_offer_contract(self):
        buyer_contract = BuyerContract.objects.create(client=self.client,
                                                      name='Home Workouts',
                                                      vertical=self.vertical)
        product = Product.objects.create(name='Quarantine Muscle Egg',
                                         short_description='testing',
                                         product_group=self.product_group)
        offer_contract = OfferContract.objects.create(client=self.client,
                                                      name='Swole Delivery To Your Utah Door',
                                                      parent=buyer_contract,
                                                      offer_data={'product_id': product.id}
                                                      )
        buyer_contract_url = '/api/buyer-product-offer-contracts/?buyer_contract={}'.format(buyer_contract.id)
        product_url = '/api/buyer-product-offer-contracts/?product={}'.format(product.id)

        buyer_contract_response = self.c.get(buyer_contract_url)
        product_response = self.c.get(product_url)
        portal = Portal.objects.get(name='Nether Portal', base_url='https://minecraft.com/{offer_id}')

        buyer_product_expected_response = [
            {
                "id": offer_contract.id,
                "offer": offer_contract.offer.id,
                "caps": {
                    "id": offer_contract.caps.id,
                    "month_caps": [],
                    "day_caps": []
                },
                "client_data": {
                    "id": offer_contract.parent.client.id,
                    "name": offer_contract.parent.client.name,
                    "slug": offer_contract.parent.client.slug
                },
                "offer_urls": [{'name': portal.name,
                                'base_url': portal.base_url,
                                'url': portal.url(offer_contract.id),
                                'id': portal.id}],
                "inherited_minimum_score": 0,
                "status": 'paused',
                "activate_at": None,
                "notes": None,
                "name": offer_contract.name,
                "inherit_geos": True,
                "inherited_minimum_score": 0,
                "minimum_score": 0,
                "offer_data": {
                    "product_id": product.id
                },
                "priority": 0,
                "client": offer_contract.parent.client.id,
                "form": offer_contract.form.id,
                "geo": offer_contract.geo.id,
                "locations_hash": None,
                "parent": offer_contract.parent.id,
                "tags": [],
                "inherited_tags": contract_serializers.TagSerializer(offer_contract.inherited_tags, many=True).data,
                "watched_by": [],
                "inherited_notes": []
            }
        ]

        self.assertEqual(buyer_contract_response.json(), buyer_product_expected_response)
        self.assertEqual(product_response.json(), buyer_product_expected_response)

    def test_inherit_geo_exception(self):
        """
         Ensure a contract cannot be created or updated with inherit_geos=True if an ancestor has inherit_geos=False
        """
        # Check for Buyer Contracts
        with self.assertRaises(buyer_exceptions.AncestorInheritGeosException):
            self.buyer_contract_inherit_geos = BuyerContract.objects.create(
                client=self.client,
                name='Inherit Geos',
                vertical=self.vertical,
                parent=self.no_geo_inherit_contract
            )

        self.buyer_contract_inherit_geos = BuyerContract.objects.create(
            client=self.client,
            name='Inherit Geos',
            vertical=self.vertical,
            parent=self.no_geo_inherit_contract,
            inherit_geos=False
        )

        self.buyer_contract_inherit_geos.inherit_geos = True
        with self.assertRaises(buyer_exceptions.AncestorInheritGeosException):
            self.buyer_contract_inherit_geos.save()

        # Check for Offer Contracts
        self.buyer_contract_inherit_geos.refresh_from_db()
        with self.assertRaises(buyer_exceptions.AncestorInheritGeosException):
            self.offer_contract_inherit = OfferContract.objects.create(
                client=self.client,
                name='Offer Trying to Inherit',
                parent=self.buyer_contract_inherit_geos,
                offer_data={'product_id': self.product_secondary.id}
            )

        self.offer_contract_inherit = OfferContract.objects.create(
            client=self.client,
            name='Offer Trying to Inherit',
            parent=self.buyer_contract_inherit_geos,
            offer_data={'product_id': self.product_secondary.id},
            inherit_geos=False
        )

        self.offer_contract_inherit.refresh_from_db()
        self.offer_contract_inherit.inherit_geos = True
        with self.assertRaises(buyer_exceptions.AncestorInheritGeosException):
            self.offer_contract_inherit.save()

    def test_is_sister_brand_check(self):
        sister_brand_pks = OfferContract.objects.filter(name__icontains='Sister OfferContract').values_list('pk',
                                                                                                            flat=True)
        data = {'exclude_sister_brands_by_offer_id': sister_brand_pks}
        is_sister_brand, exceptions = self.buyer_contract.is_sister_brand(data)
        self.assertTrue(is_sister_brand)
        self.assertEquals(str(exceptions), "[ContractIsSisterBrand(<BuyerContract: Online Fitness ({})>)]".format(
            self.buyer_contract.pk))
        sister_brand_pks = Offer.objects.filter(contract__name__icontains='Sister Offer').values_list('pk', flat=True)
        data = {'exclude_sister_brands_by_offer_id': sister_brand_pks}
        is_sister_brand, exceptions = self.buyer_contract.is_sister_brand(data)
        self.assertTrue(is_sister_brand)
        self.assertEquals(str(exceptions), "[ContractIsSisterBrand(<BuyerContract: Online Fitness ({})>)]".format(
            self.buyer_contract.pk))

    def test_is_below_minimum_rpl(self):
        self.buyer_contract_tertiary.parent = self.buyer_contract
        self.buyer_contract_tertiary.save()
        is_below_minimum_rpl, exceptions = self.buyer_contract_tertiary.is_below_minimum_rpl(self.partner_contract,
                                                                                             self.buyer_contract_tertiary.inherited_rpl)
        self.assertTrue(is_below_minimum_rpl)
        self.assertEquals(str(exceptions), "[ContractIsBelowMinimumRpl(<BuyerContract: Military Press ({})>)]".format(
            self.buyer_contract_tertiary.pk))
        self.buyer_contract_tertiary.parent = None
        self.buyer_contract_tertiary.save()

    def test_buyer_group_duplicate_lead(self):
        lead = Lead.objects.create(data={'lead_data': {'email': 'apple123@gmail.com'}}, offer=self.offer_1,
                                   sold_at=datetime.now())
        is_buyer_group_dupe, exceptions = self.buyer_contract_secondary.check_leads_in_buyer_group('apple123@gmail.com')
        self.assertEqual(is_buyer_group_dupe, True)
        self.assertEquals(str(exceptions), "[BuyerGroupDuplicateLeadException(<BuyerGroup: BuyerGroup: National Gyms>, "
                                           "<BuyerContract: Home Workouts ({})>, \'apple123@gmail.com\', "
                                           "<QuerySet [<Lead: Lead {} None None>]>)]".format(
            self.buyer_contract_secondary.pk, lead.pk))

    def test_buyer_document_search_and_update(self):
        """ Tests that django_elasticsearch_dsl populates and updates Elastic in sync with db """

        # Reindex first
        es_command = Command()
        es_command.handle(action='rebuild',
                          models=['buyers.BuyerContract'], force=True,
                          parallel=False, count=[], refresh=[])

        first_contract = BuyerContract.objects.first()
        contract_in_elastic = BuyerContractDocument.search().query("match", id=first_contract.id).execute()[0]
        self.assertEqual(first_contract.id, contract_in_elastic.id)
        self.assertTrue(first_contract.status, 'paused')

        first_contract.status = 'active'
        first_contract.save()
        updated_contract = BuyerContractDocument.search().query("match", id=first_contract.id).execute()[0]
        self.assertEqual(first_contract.status, updated_contract.status)

        first_contract.status = 'paused'
        first_contract.save()
