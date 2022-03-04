from datetime import datetime, date, timedelta
from decimal import Decimal

import pytz
from django.db import IntegrityError
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, BuyerGroup, Offer, OfferContract
from integrations.models import ApiIntegrationContract
from caps.models import MonthCap, DayCap, Caps
from clients.models import Client as ClientModel
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.models import ContractRelation, Tag, Vertical
from deliveries.models import BuyerDelivery, BaseDelivery
from leads.models import Lead
from neutron.exceptions import ProtectedObjectDeleteException
from partners.models import Campaign, PartnerContract, PricingTierGroup, \
    PricingTier, Channel
from products.models.core_models import Brand, Product, ProductGroup


class ContractTests(TenantTestCase):
    def setUp(self):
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
            vertical=self.vertical
        )

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client,
            name='PC Main',
            pricing_tier_group=self.tier_group,
            vertical=self.vertical
        )
        self.partner_contract_secondary = PartnerContract.objects.create(
            client=self.client,
            name='PC Secondary',
            vertical=self.vertical
        )

        # Create Integration Contracts
        self.integration_contract = ApiIntegrationContract.objects.create(
            client=self.client,
            order=1,
            name='Integration Contract Main',
            vertical=self.vertical
        )
        self.integration_contract_secondary = ApiIntegrationContract.objects.create(
            client=self.client,
            order=2,
            name='Integration Contract Secondary',
            vertical=self.vertical
        )

        # Create tags
        self.tag0 = Tag.objects.create(name="clouds")
        self.tag1 = Tag.objects.create(name="stars")
        self.tag2 = Tag.objects.create(name="trees")
        self.tag3 = Tag.objects.create(name="flowers")
        self.tag4 = Tag.objects.create(name="earthworms")
        self.tag5 = Tag.objects.create(name="lava")
        self.tag6 = Tag.objects.create(name="java")
        self.tag7 = Tag.objects.create(name="python")

        # Create Contract Relations
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
        )

        self.contract_relation_secondary = ContractRelation.objects.create(
            integration_contract=self.integration_contract,
            partner_contract=self.partner_contract,
        )
        # These two are for def test_integration_bulk_update_suppressions(self):
        self.contract_relation_tertiary = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract_secondary,
            partner_contract=self.partner_contract_secondary,
        )

        self.contract_relation_quaternary = ContractRelation.objects.create(
            integration_contract=self.integration_contract_secondary,
            partner_contract=self.partner_contract_secondary,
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
        self.integration_contract_url = '/api/api-integration-contracts/'
        self.contract_relation_url = '/api/contract-relations/'
        self.watched_contracts_url = '/api/watched-contracts/'
        self.channel_url = '/api/channels/'
        self.caps_calendar_url = '/api/caps-calendar/'
        self.group_api_url = '/api/pricing-tier-groups/'
        self.tier_api_url = '/api/pricing-tiers/'
        self.bulk_edit_suppression_api_url = '/api/bulk-update-suppressions/'
        self.copy_partner_suppression_api = '/api/copy-partner-suppressions/'
        self.copy_buyer_suppression_api = '/api/copy-buyer-suppressions/'
        self.copy_integration_suppression_api = '/api/copy-integration-suppressions/'
        self.schedule_buyer_contract_api = '/api/schedule-start/buyers/'
        self.schedule_partner_contract_api = '/api/schedule-start/partners/'
        self.offer_contract_url = '/api/offer-contracts/'
        self.tag_url = '/api/tags/'

    def test_inherited_revenue_method(self):
        self.assertEqual(self.buyer_contract.revenue_method, self.delivery_main)

        child_buyer = BuyerContract.objects.create(
            parent=self.buyer_contract, client=self.client, name='Child buyer', vertical=self.vertical)

        self.assertEqual(child_buyer.inherited_revenue_method, self.delivery_main)

        child_buyer.revenue_method = self.delivery_secondary
        child_buyer.save()

        self.assertEqual(child_buyer.inherited_revenue_method, self.delivery_secondary)

        with self.assertRaises(contract_exceptions.InvalidContractTypeException):
            return self.partner_contract.inherited_revenue_method

    def test_contract_relation_caps(self):
        """
        Test Caps stays same after save
        """
        # Check for Caps on Contract Relation
        self.assertIsInstance(self.contract_relation.caps, Caps)

        # Save and check caps again
        caps_pk = self.contract_relation.caps.pk
        self.contract_relation.suppressed = True
        self.contract_relation.save()

        self.assertEqual(caps_pk, self.contract_relation.caps.pk)

    def test_update_contract_relation_suppression(self):
        """
        Test Contract Relation API to update suppressions
        """
        contract_relation_url = '{}{}/'.format(self.contract_relation_url, self.contract_relation.pk)
        contract_relation_response = self.c.get(contract_relation_url)
        self.assertFalse(contract_relation_response.json().get('suppressed'))

        update_data = {'suppressed': True}
        contract_relation_update_response = self.c.patch(
            contract_relation_url,
            content_type='application/json',
            data=update_data
        )

        self.assertTrue(contract_relation_update_response.json().get('suppressed'))

    def test_custom_pricing_tier(self):
        # Test that contract relation has no pricing tier group
        contract_relation_url = '{}{}/'.format(self.contract_relation_url, self.contract_relation.pk)
        contract_relation_response = self.c.get(contract_relation_url)
        self.assertFalse(contract_relation_response.json().get('pricing_tier_group'))

        update_data = {'pricing_tier_group': self.custom_tier.pk}
        contract_relation_update_response = self.c.patch(
            contract_relation_url,
            content_type='application/json',
            data=update_data
        )

        self.assertEqual(contract_relation_update_response.json().get('pricing_tier_group'),
                         self.custom_tier.pk)

    def test_caps_before_limit(self):
        contract_relation_url = '{}{}/'.format(self.contract_relation_url, self.contract_relation.pk)
        response = self.c.get(contract_relation_url)
        self.assertFalse(response.json()['caps']['month_caps'])
        self.assertFalse(response.json()['caps']['day_caps'])

        # month_cap_is_capped
        self.assertFalse(self.contract_relation.month_cap_is_capped(
            self.month_date.date())[0])
        # day_cap_is_capped
        self.assertFalse(self.contract_relation.day_cap_is_capped(
            self.day_date.date())[0])
        # month_cap_leads_count
        self.assertEqual(self.contract_relation.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date.date())), 0)
        # day_cap_leads_count
        self.assertEqual(self.contract_relation.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date.date())), 0)
        # month_cap_leads_sold_count
        self.assertEqual(self.contract_relation.month_cap_leads_sold_count(
            MonthCap.objects.get(date=self.month_date.date())), 0)
        # day_cap_leads_sold_count
        self.assertEqual(self.contract_relation.day_cap_leads_sold_count(
            DayCap.objects.get(date=self.day_date.date())), 0)

        # is_capped for contract relation
        self.assertFalse(self.contract_relation.is_capped(self.day_date)[0])

    def test_caps_after_limit(self):
        self.contract_relation.caps = self.caps
        self.buyer_contract.save()
        self.create_leads()

        # month_cap_is_capped
        self.assertTrue(self.contract_relation.month_cap_is_capped(
            self.month_date.date())[0])
        # day_cap_is_capped
        self.assertTrue(self.contract_relation.day_cap_is_capped(
            self.day_date.date())[0])
        # month_cap_leads_count
        self.assertEqual(self.contract_relation.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date.date())), 5)
        # day_cap_leads_count
        self.assertEqual(self.contract_relation.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date.date())), 5)
        # month_cap_leads_sold_count
        self.assertEqual(self.contract_relation.month_cap_leads_sold_count(
            MonthCap.objects.get(date=self.month_date.date())), 5)
        # day_cap_leads_sold_count
        self.assertEqual(self.contract_relation.day_cap_leads_sold_count(
            DayCap.objects.get(date=self.day_date.date())), 5)
        # sold_leads_count_by_month_queryset
        self.assertEqual(
            self.contract_relation.sold_leads_by_month_queryset(
                1, self.month_date)[0]['sold'], 5)
        # sold_leads_count_by_day_queryset
        self.assertEqual(
            self.contract_relation.sold_leads_by_day_queryset(
                1, self.day_date)[0]['sold'], 5)

        # is_capped for contract relation
        self.assertTrue(self.contract_relation.is_capped(self.day_date)[0])

    def test_contract_relation_caps_calendar_creation(self):
        """
        Test Creation Of Buyer Contract Caps Calendar to make sure caps, suppressions,
        is_capped,  and leads all return correct values for month and day
        """

        # Add caps to contract relation
        self.contract_relation.caps = self.caps
        self.contract_relation.save()
        self.create_leads()

        caps_calendar_response = self.c.get('/api/caps-calendar/relations/{}/'.format(
            self.contract_relation.pk), data={
            'date': self.day_date.strftime('%Y-%m-%d')
        })

        calendar = caps_calendar_response.json()

        month_date = self.month_date.date()
        day_date = self.day_date.date()

        for month in calendar['month_caps']:
            if month['date'] == month_date.strftime('%Y-%m-%d'):
                month_cap_pk = MonthCap.objects.get(date=month['date']).pk
                self.assertEqual(month_cap_pk, month['id'])
                month_limit = month['limit']
                month_leads_sold = month['sold']
                month_is_capped = month['is_capped']

        for day in calendar['day_caps']:
            if day['date'] == day_date.strftime('%Y-%m-%d'):
                day_cap_pk = DayCap.objects.get(date=day['date']).pk
                self.assertEqual(day_cap_pk, day['id'])
                day_limit = day['limit']
                day_leads_sold = day['sold']
                day_is_capped = day['is_capped']

        # test month_cap_is_capped & day_cap_is_capped vs caps calendar
        self.assertEqual(self.contract_relation.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(self.contract_relation.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(self.contract_relation.month_cap_leads_sold_count(
            MonthCap.objects.get(date=month_date)), month_leads_sold)
        self.assertEqual(self.contract_relation.day_cap_leads_sold_count(
            DayCap.objects.get(date=day_date)), day_leads_sold)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(self.contract_relation.caps.monthcap_set.get(
            date__month=month_date.month).limit, month_limit)
        self.assertEqual(self.contract_relation.caps.daycap_set.get(
            date=day_date).limit, day_limit)

    # Returns Suppression Response for Contract_relation_pk passed in
    def suppressed_response(self, contract_relation_pk):
        # Assert that suppression is False
        relation_url = '{}{}/'.format(self.contract_relation_url, contract_relation_pk)
        relation_response = self.c.get(relation_url)
        return relation_response.json()['suppressed']

    def test_buyer_bulk_update_suppressions(self):

        is_suppressed = self.suppressed_response(contract_relation_pk=self.contract_relation.pk)
        self.assertFalse(is_suppressed)

        suppressed = True
        request_data = {
            'suppressed': suppressed,
            'buyer_contracts': [self.buyer_contract.pk],
            'partner_contracts': [self.partner_contract.pk],
        }
        suppression_response = self.c.post(self.bulk_edit_suppression_api_url, data=request_data)

        # Check that the ContractRelation is suppressed
        primary_relation = ContractRelation.objects.get(
            partner_contract=self.partner_contract, buyer_contract=self.buyer_contract)
        response_data = [
            {
                'id': primary_relation.pk,
                'suppressed': primary_relation.suppressed,
                'buyer_contract': primary_relation.buyer_contract.pk,
                'partner_contract': primary_relation.partner_contract.pk,
                'integration_contract': primary_relation.integration_contract
            },
        ]
        self.assertEqual(suppression_response.json(), response_data)

    def test_integration_bulk_update_suppressions(self):

        is_suppressed = self.suppressed_response(contract_relation_pk=self.contract_relation_secondary.pk)
        self.assertFalse(is_suppressed)

        suppressed = True
        request_data = {
            'suppressed': suppressed,
            'partner_contracts': [self.partner_contract.pk],
            'integration_contracts': [self.integration_contract.pk],
        }
        suppression_response = self.c.post(self.bulk_edit_suppression_api_url, data=request_data)

        # Check that the ContractRelation is suppressed
        primary_relation = ContractRelation.objects.get(
            partner_contract=self.partner_contract, integration_contract=self.integration_contract)
        response_data = [
            {
                'id': primary_relation.pk,
                'suppressed': primary_relation.suppressed,
                'buyer_contract': primary_relation.buyer_contract,
                'partner_contract': primary_relation.partner_contract.pk,
                'integration_contract': primary_relation.integration_contract.pk
            },
        ]
        self.assertEqual(suppression_response.json(), response_data)

    def test_integration_buyer_bulk_update_suppressions(self):

        is_buyer_suppressed = self.suppressed_response(contract_relation_pk=self.contract_relation_tertiary.pk)
        is_integration_suppressed = self.suppressed_response(contract_relation_pk=self.contract_relation_quaternary.pk)

        self.assertFalse(is_buyer_suppressed)
        self.assertFalse(is_integration_suppressed)

        # Checks if passing in integration contracts AND buyer contracts
        suppressed = True
        request_data = {
            'suppressed': suppressed,
            'buyer_contracts': [self.buyer_contract_secondary.pk],
            'partner_contracts': [self.partner_contract_secondary.pk],
            'integration_contracts': [self.integration_contract_secondary.pk],
        }

        suppression_response = self.c.post(self.bulk_edit_suppression_api_url, data=request_data)

        buyer_relation = ContractRelation.objects.get(
            partner_contract=self.partner_contract_secondary, buyer_contract=self.buyer_contract_secondary)

        integration_relation = ContractRelation.objects.get(
            partner_contract=self.partner_contract_secondary, integration_contract=self.integration_contract_secondary)

        response_data = [
            {
                'id': buyer_relation.pk,
                'suppressed': buyer_relation.suppressed,
                'buyer_contract': buyer_relation.buyer_contract.pk,
                'partner_contract': buyer_relation.partner_contract.pk,
                'integration_contract': buyer_relation.integration_contract
            },
            {
                'id': integration_relation.pk,
                'suppressed': integration_relation.suppressed,
                'buyer_contract': integration_relation.buyer_contract,
                'partner_contract': integration_relation.partner_contract.pk,
                'integration_contract': integration_relation.integration_contract.pk
            }
        ]

        self.assertEqual(suppression_response.json(), response_data)

    def test_copy_suppressions(self):
        # Test integration contract copy suppressions
        # Assert that ic has one contract relation
        self.assertEqual(self.integration_contract.contract_relations.count(), 1)

        # Copy integration contract suppression to other integration contract
        new_integration_contract = ApiIntegrationContract.objects.create(
            client=self.client, order=3, name='New Integration Contract', vertical=self.vertical)
        new_contract_relation = ContractRelation.objects.create(
            integration_contract=new_integration_contract,
            partner_contract=self.partner_contract,
            caps=Caps.objects.create())

        post_data = {
            'source_contract': new_integration_contract.pk,
            'destination_contracts': [self.integration_contract_secondary.pk]
        }

        copy_request = self.c.post(self.copy_integration_suppression_api, data=post_data)
        created_relation = self.integration_contract_secondary.contract_relations.last()
        response_data = {
            'new_relations_created': [{
                "id": created_relation.pk,
                "suppressed": new_contract_relation.suppressed,
                "buyer_contract": new_contract_relation.buyer_contract,
                "integration_contract": self.integration_contract_secondary.pk,
                "partner_contract": self.partner_contract.pk
            }],
            'existing_relations': []
        }

        self.assertEqual(copy_request.json(), response_data)

        # Test buyer contract copy suppressions
        # Assert that bc has one contract relation
        self.assertEqual(self.buyer_contract.contract_relations.count(), 1)

        # Copy buyer contract suppression to other buyer contract
        new_buyer_contract = BuyerContract.objects.create(client=self.client, name='My Contract',
                                                          vertical=self.vertical)
        new_contract_relation = ContractRelation.objects.create(
            buyer_contract=new_buyer_contract,
            partner_contract=self.partner_contract,
            caps=Caps.objects.create())

        post_data = {
            'source_contract': new_buyer_contract.pk,
            'destination_contracts': [self.buyer_contract_secondary.pk]
        }

        copy_request = self.c.post(self.copy_buyer_suppression_api, data=post_data)
        created_relation = self.buyer_contract_secondary.contract_relations.last()
        response_data = {
            'new_relations_created': [{
                "id": created_relation.pk,
                "suppressed": new_contract_relation.suppressed,
                "buyer_contract": self.buyer_contract_secondary.pk,
                "integration_contract": new_contract_relation.integration_contract,
                "partner_contract": self.partner_contract.pk
            }],
            'existing_relations': []
        }

        self.assertEqual(copy_request.json(), response_data)
        # Copy partner contract suppression to other buyer contract
        new_partner_contract = PartnerContract.objects.create(
            client=self.client, name='PC Main', vertical=self.vertical)
        contract_relation_caps = Caps.objects.create()
        new_contract_relation = ContractRelation.objects.create(partner_contract=new_partner_contract,
                                                                buyer_contract=self.buyer_contract,
                                                                caps=contract_relation_caps,
                                                                suppressed=True)
        post_data = {
            'source_contract': new_partner_contract.pk,
            'destination_contracts': [self.partner_contract_secondary.pk]
        }

        copy_request = self.c.post(self.copy_partner_suppression_api, data=post_data)
        response_data = {
            'new_relations_created': [{
                "id": ContractRelation.objects.last().pk,
                "suppressed": new_contract_relation.suppressed,
                "buyer_contract": new_contract_relation.buyer_contract.pk,
                "integration_contract": new_contract_relation.integration_contract,
                "partner_contract": self.partner_contract_secondary.pk
            }],
            'existing_relations': []
        }

        self.assertEqual(copy_request.json(), response_data)

    def test_update_contract_activate_at(self):
        # Assert that no schedules exists
        buyer_response = self.c.get('{}{}/'.format(self.buyer_url, self.buyer_contract.pk))
        partner_response = self.c.get('{}{}/'.format(self.partner_url, self.partner_contract.pk))
        self.assertFalse(buyer_response.json()['activate_at'])
        self.assertFalse(partner_response.json()['activate_at'])

        buyer_response = self.c.get('{}{}/'.format(self.buyer_url, self.buyer_contract_secondary.pk))
        partner_response = self.c.get('{}{}/'.format(self.partner_url, self.partner_contract_secondary.pk))
        self.assertFalse(buyer_response.json()['activate_at'])
        self.assertFalse(partner_response.json()['activate_at'])

        # Add schedules
        start_at = datetime.now(tz=pytz.utc) + timedelta(days=7)
        start_at = start_at.strftime('%Y-%m-%dT%H:%m:%SZ')
        # Buyer contracts
        post_data = {
            "contracts": [self.buyer_contract.pk, self.buyer_contract_secondary.pk],
            "start": start_at
        }

        response = self.c.post(self.schedule_buyer_contract_api, data=post_data)
        for contract in response.json():
            self.assertEqual(contract['activate_at'], start_at)

        # Partner Contracts
        post_data = {
            "contracts": [self.partner_contract.pk, self.partner_contract_secondary.pk],
            "start": start_at
        }

        response = self.c.post(self.schedule_partner_contract_api, data=post_data)
        for contract in response.json():
            self.assertEqual(contract['activate_at'], start_at)

        # Try to set date in the past
        start_at = str(date.today() - timedelta(days=7))
        post_data = {
            "contracts": [self.buyer_contract.pk, self.buyer_contract_secondary.pk],
            "start": start_at
        }

        response = self.c.post(self.schedule_buyer_contract_api, data=post_data)
        self.assertEqual(response.json()['start'], ['Start date must be in the future!'])

    def test_contract_tags(self):
        post_data = {
            "tags": [self.tag0.pk, self.tag1.pk, self.tag2.pk, self.tag3.pk]
        }
        buyer_endpoint = '{}{}/'.format(self.buyer_url, self.buyer_contract.pk)
        partner_endpoint = '{}{}/'.format(self.partner_url, self.partner_contract.pk)
        integration_endpoint = '{}{}/'.format(self.integration_contract_url, self.integration_contract.pk)

        for endpoint in [buyer_endpoint, partner_endpoint, integration_endpoint]:
            response = self.c.patch(endpoint, content_type="application/json", data=post_data)
            self.assertEqual(post_data.get("tags"), response.json().get("tags"))

        # add duplicate tags test
        for endpoint in [buyer_endpoint, partner_endpoint, integration_endpoint]:
            response = self.c.patch(endpoint, content_type="application/json", data=post_data)
            self.assertEqual(post_data.get("tags"), response.json().get("tags"))

        # tag name case insensitive test
        self.assertEqual(self.c.post('{}'.format(self.tag_url), {"name": "WHY ARE YOU RUNNING"}).status_code, 400)

        # tag unique name test
        with self.assertRaises(IntegrityError):
            Tag.objects.create(name="python")

    def test_buyer_contract_inherited_tags(self):
        sky_buyer = BuyerContract.objects.create(
            client=self.client,
            name='sky',
            buyer_group=self.buyer_group,
            rpl=10,
            vertical=self.vertical)
        ground_buyer = BuyerContract.objects.create(
            client=self.client,
            name='ground',
            rpl=10,
            vertical=self.vertical,
            parent=sky_buyer)
        underground_buyer = BuyerContract.objects.create(
            client=self.client,
            name='underground',
            rpl=30,
            vertical=self.vertical,
            parent=ground_buyer)
        offer_contract = OfferContract.objects.create(
            client=self.client,
            name='offer',
            parent=underground_buyer,
            offer_data={'product_id': self.product.id}
        )
        self.add_tags((self.tag0, self.tag1), (sky_buyer,))
        self.add_tags((self.tag2, self.tag3), (ground_buyer,))
        self.add_tags((self.tag4, self.tag5), (underground_buyer,))
        self.add_tags((self.tag6, self.tag7), (offer_contract,))
        self.assertEqual(list(sky_buyer.inherited_tags), [self.tag0, self.tag1])
        self.assertEqual(list(ground_buyer.inherited_tags), [self.tag0, self.tag1, self.tag2, self.tag3])
        self.assertEqual(list(underground_buyer.inherited_tags), [self.tag0, self.tag1, self.tag2, self.tag3,
                                                                  self.tag4, self.tag5])
        self.assertEqual(list(offer_contract.inherited_tags), [self.tag0, self.tag1,
                                                               self.tag2, self.tag3, self.tag4, self.tag5, self.tag6,
                                                               self.tag7])

    def test_partner_contract_inherited_tags(self):
        sky_partner = PartnerContract.objects.create(
            client=self.client,
            name="sky",
            vertical=self.vertical
        )
        ground_partner = PartnerContract.objects.create(
            client=self.client,
            name="ground",
            parent=sky_partner,
            vertical=self.vertical
        )
        underground_partner = PartnerContract.objects.create(
            client=self.client,
            name="underground",
            parent=ground_partner,
            vertical=self.vertical
        )
        self.add_tags((self.tag0, self.tag1), (sky_partner,))
        self.add_tags((self.tag2, self.tag3), (ground_partner,))
        self.add_tags((self.tag4, self.tag5), (underground_partner,))
        self.assertEqual(list(sky_partner.inherited_tags), [self.tag0, self.tag1])
        self.assertEqual(list(ground_partner.inherited_tags), [self.tag0, self.tag1, self.tag2, self.tag3])
        self.assertEqual(list(underground_partner.inherited_tags), [self.tag0, self.tag1, self.tag2, self.tag3,
                                                                    self.tag4, self.tag5])

    def test_api_integration_contract_inherited_tags(self):
        sky_api_integration = ApiIntegrationContract.objects.create(
            client=self.client,
            name="sky",
            order=1,
            vertical=self.vertical
        )
        ground_api_integration = ApiIntegrationContract.objects.create(
            client=self.client,
            name="ground",
            parent=sky_api_integration,
            order=1,
            vertical=self.vertical
        )
        underground_api_integration = ApiIntegrationContract.objects.create(
            client=self.client,
            name="underground",
            parent=ground_api_integration,
            order=1,
            vertical=self.vertical
        )
        self.add_tags((self.tag0, self.tag1), (sky_api_integration,))
        self.add_tags((self.tag2, self.tag3), (ground_api_integration,))
        self.add_tags((self.tag4, self.tag5), (underground_api_integration,))
        self.assertEqual(list(sky_api_integration.inherited_tags), [self.tag0, self.tag1])
        self.assertEqual(list(ground_api_integration.inherited_tags), [self.tag0, self.tag1, self.tag2, self.tag3])
        self.assertEqual(list(underground_api_integration.inherited_tags), [self.tag0, self.tag1, self.tag2, self.tag3,
                                                                            self.tag4, self.tag5])

    def test_watched_contracts(self):
        # Check Post
        watched_contracts_data = {
            "partnercontracts": [self.partner_contract.id],
            "buyercontracts": [self.buyer_contract.id],
            "offercontracts": [self.offer_contract.id],
            "apiintegrationcontracts": [self.integration_contract.id]
        }

        post_response = self.c.post(self.watched_contracts_url, data=watched_contracts_data)

        self.assertEqual(watched_contracts_data, post_response.json())

        # Check Get
        response = self.c.get(self.watched_contracts_url)
        self.assertEqual(response.json(), watched_contracts_data)

        # Check Delete
        remove_contracts_data = {
            "partnercontracts": [self.partner_contract.id],
        }
        put_response = self.c.put(self.watched_contracts_url,
                                  data=remove_contracts_data,
                                  content_type='application/json')
        expected_put_response = {
            "partnercontracts": [],
            "buyercontracts": [self.buyer_contract.id],
            "offercontracts": [self.offer_contract.id],
            "apiintegrationcontracts": [self.integration_contract.id]
        }
        self.assertEqual(put_response.json(), expected_put_response)

    def test_protected_object_exception(self):
        partner_contract_channel = Channel.objects.create(name='Specific Partner Channel')
        PartnerContract.objects.create(
            client=self.client,
            name='I am n3rdn1nja try and delete me',
            channel=partner_contract_channel,
            vertical=self.vertical
        )
        with self.assertRaises(ProtectedObjectDeleteException):
            partner_contract_channel.delete()

    def add_tags(self, tags, contracts):
        for contract_instance in contracts:
            for tag in tags:
                contract_instance.tags.add(tag)
                self.refresh_instance(contract_instance)

    def refresh_instance(self, instance):
        instance.refresh_from_db()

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

    def test_inherited_notes(self):
        self.buyer_contract.notes = "Please would you tell me, why your cat grins like that?"
        self.buyer_contract_secondary.notes = "It's a Cheshire cat."
        self.partner_contract.notes = "and that's why. Pig!"
        self.partner_contract_secondary.notes = "I didn't know that Cheshire cats always grinned"
        self.integration_contract.notes = "in fact, I didn't know that cats could grin."
        self.integration_contract_secondary.notes = "They all can and most of 'em do."
        self.offer_contract.notes = "I don't know of any that do."

        self.buyer_contract_secondary.parent = self.buyer_contract
        self.partner_contract_secondary.parent = self.partner_contract
        self.integration_contract_secondary.parent = self.integration_contract

        self.buyer_contract.save()
        self.buyer_contract_secondary.save()
        self.partner_contract.save()
        self.partner_contract_secondary.save()
        self.integration_contract.save()
        self.integration_contract_secondary.save()
        self.offer_contract.save()

        buyer_contract_response = self.c.get('{}{}/'.format(self.buyer_url, self.buyer_contract.pk))
        self.assertEqual(buyer_contract_response.json()['inherited_notes'], [{'pk': self.buyer_contract.pk,
                                                                             'notes': self.buyer_contract.notes,
                                                                              'type': 'BuyerContract'}])
        buyer_contract_secondary_response = self.c.get('{}{}/'.format(self.buyer_url, self.buyer_contract_secondary.pk))
        self.assertEqual(buyer_contract_secondary_response.json()['inherited_notes'], [{'pk': self.buyer_contract.pk,
                                                                                       'notes': self.buyer_contract.notes,
                                                                                        'type': 'BuyerContract'},
                                                                                       {'pk': self.buyer_contract_secondary.pk,
                                                                                        'notes': self.buyer_contract_secondary.notes,
                                                                                        'type': 'BuyerContract'}])
        partner_contract_response = self.c.get('{}{}/'.format(self.partner_url, self.partner_contract.pk))
        self.assertEqual(partner_contract_response.json()['inherited_notes'], [{'pk': self.partner_contract.pk,
                                                                                'notes': self.partner_contract.notes,
                                                                                'type': 'PartnerContract'}])
        partner_contract_secondary_response = self.c.get('{}{}/'.format(self.partner_url, self.partner_contract_secondary.pk))
        self.assertEqual(partner_contract_secondary_response.json()['inherited_notes'], [{'pk': self.partner_contract.pk,
                                                                                          'notes': self.partner_contract.notes,
                                                                                          'type': 'PartnerContract'},
                                                                                         {'pk': self.partner_contract_secondary.pk,
                                                                                          'notes': self.partner_contract_secondary.notes,
                                                                                          'type': 'PartnerContract'}])
        integration_contract_response = self.c.get('{}{}/'.format(self.integration_contract_url, self.integration_contract.pk))
        self.assertEqual(integration_contract_response.json()['inherited_notes'], [{'pk': self.integration_contract.pk,
                                                                                    'notes': self.integration_contract.notes,
                                                                                    'type': 'ApiIntegrationContract'}])
        integration_contract_secondary_response = self.c.get('{}{}/'.format(self.integration_contract_url, self.integration_contract_secondary.pk))
        self.assertEqual(integration_contract_secondary_response.json()['inherited_notes'], [{'pk': self.integration_contract.pk,
                                                                                              'notes': self.integration_contract.notes,
                                                                                              'type': 'ApiIntegrationContract'},
                                                                                             {'pk': self.integration_contract_secondary.pk,
                                                                                              'notes': self.integration_contract_secondary.notes,
                                                                                              'type': 'ApiIntegrationContract'}])
        offer_contract_secondary_response = self.c.get('{}{}/'.format(self.offer_contract_url, self.offer_contract.pk))
        self.assertEqual(offer_contract_secondary_response.json()['inherited_notes'], [{'pk': self.offer_contract.pk,
                                                                                        'notes': self.offer_contract.notes,
                                                                                        'type': 'OfferContract'},
                                                                                       {'pk': self.buyer_contract.pk,
                                                                                        'notes': self.buyer_contract.notes,
                                                                                        'type': 'BuyerContract'}])

        self.buyer_contract_secondary.parent = None
        self.partner_contract_secondary.parent = None
        self.integration_contract_secondary.parent = None

        self.buyer_contract_secondary.save()
        self.partner_contract_secondary.save()
        self.integration_contract_secondary.save()
