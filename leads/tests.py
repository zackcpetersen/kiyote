import copy
import re
import uuid
from datetime import datetime
from decimal import Decimal

import pytz
from django.http import QueryDict
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer, OfferContract, BuyerGroup
from caps.models import Caps, MonthCap
from clients.models import Client
from contracts import constants as contract_constants
from contracts.models import ContractRelation, Vertical
from deliveries import constants as delivery_constants
from deliveries.models import BuyerDelivery, IntegrationDelivery, BaseDelivery
from forms import models as form_models
from geos.models import Geo
from integrations.models import ApiIntegrationContract, LeadHoopIntegrationSearch, LeadHoopApiIntegration
from leads.controllers import LeadCreationController, LeadStageController
from leads import constants as lead_constants
from leads import exceptions as lead_exceptions
from leads.forms import LeadDirectSubmissionForm
from leads.models import CapTransaction, DeliveryTransaction, Lead, Reason, RegexPiece, ReasonMapping
from leads.stages import *
from locations.constants import SCOPE_POSTAL_CODE
from locations.models import Location
from kiyote.test_utils import MockRequest
from organizations.models import Organization
from partners.models import Campaign, Channel, PartnerContract, PricingTier, PricingTierGroup
from products.models.core_models import Brand, Product, ProductGroup
from products.models.education_models import Campus, EducationProduct
from search.models import ParentSearch


class LeadTests(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None
        # Create Clients
        self.client = Client.objects.create(name='Powerlifting Gyms Utah',
                                            slug='powerlifting-gym-utah')

        # Create BuyerContracts
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.channel = Channel.objects.create(name="Test")
        self.buyer_contract = BuyerContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.client, name='Utah Gyms', vertical=self.vertical)

        self.integration_contract = ApiIntegrationContract.objects.create(
            client=self.client,
            order=1,
            name='Integration Contract Main',
            vertical=self.vertical
        )

        # Create base delivery
        self.base_delivery = BaseDelivery.objects.create(
            type='MockHttpPostDelivery',
            target='localhost:8000/api/submit/',
        )

        # Create Tier J
        self.tier_j = PricingTierGroup.objects.create(name='Tier J')

        self.zero_to_ten = PricingTier.objects.create(
            pricing_tier_group=self.tier_j,
            lower_bound=Decimal(0.0),
            upper_bound=Decimal(9.99),
            payout=Decimal(2.5)
        )
        self.ten_to_nineteen = PricingTier.objects.create(
            pricing_tier_group=self.tier_j,
            lower_bound=Decimal(10.0),
            upper_bound=Decimal(18.99),
            payout=Decimal(7.5)
        )
        self.nineteen_to_twenty_five = PricingTier.objects.create(
            pricing_tier_group=self.tier_j,
            lower_bound=Decimal(19.0),
            upper_bound=Decimal(25.99),
            payout=Decimal(13.5)
        )

        # Create Custom Pricing Tier Group
        self.custom_tier_group = PricingTierGroup.objects.create(name='CustomTier')

        self.zero_one_hundred = PricingTier.objects.create(
            pricing_tier_group=self.custom_tier_group,
            lower_bound=Decimal(0.0),
            upper_bound=Decimal(99.99),
            payout=Decimal(15.0)
        )
        self.one_hundred_two_hundred = PricingTier.objects.create(
            pricing_tier_group=self.custom_tier_group,
            lower_bound=Decimal(100.0),
            upper_bound=Decimal(199.99),
            payout=Decimal(75.0)
        )

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads United',
            pricing_tier_group=self.tier_j, vertical=self.vertical, ping_back_url='http://www.google.com',
            status=contract_constants.STATUS_ACTIVE,
            response_parser='TestMockResponseParser', preprocessor='MockPreprocessor')

        # Create contract relation
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
            caps=Caps.objects.create()
        )

        # Create Campaign object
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
            status=contract_constants.STATUS_ACTIVE,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)
        self.offer_contract_secondary = OfferContract.objects.create(
            client=self.client,
            name='Secondary Offer Contract',
            parent=self.buyer_contract,
            status=contract_constants.STATUS_ACTIVE,
            offer_data={'product_id': self.product.id}
        )
        self.offer_secondary = Offer.objects.get(name=self.offer_contract_secondary.name)

        self.lead = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={'fusion_file_id': '10',
                                                            'submit_data': {'email': 'test@gmail.com',
                                                                            'phone': 8011231234},
                                                            'lead_data': {'email': 'test@gmail.com',
                                                                          'phone': 8011231234}})
        self.lead_secondary = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={
                'submit_data': {'email': 'integration@contract.com'},
                'lead_data': {'email': 'integration@contract.com'}
            }
        )

        self.location_84102 = Location.objects.create(name='84102', code='84102', scope=SCOPE_POSTAL_CODE)

        # Channel Stage Test Setup
        self.channel_buyer = BuyerContract.objects.create(client=self.client,
                                                          name='Descendant Channel Buyer',
                                                          vertical=self.vertical,
                                                          parent=self.buyer_contract, )
        self.channel_offer_contract = OfferContract.objects.create(client=self.client,
                                                                   name='Descendant Channel Offer Contract',
                                                                   parent=self.channel_buyer,
                                                                   offer_data={'product_id': self.product.id})
        self.channel_offer = Offer.objects.get(name=self.channel_offer_contract.name)

        self.channel_lead = Lead.objects.create(
            campaign=self.campaign, offer=self.channel_offer, sold_at=datetime.now(tz=pytz.UTC)
        )

        # Geo Stage Test Setup
        test_geo = Geo.objects.create()
        test_geo.locations.add(self.location_84102)

        self.geo_buyer = BuyerContract.objects.create(client=self.client,
                                                      name='Descendant Geo Buyer',
                                                      vertical=self.vertical,
                                                      parent=self.buyer_contract,
                                                      geo=test_geo)
        self.geo_offer_contract = OfferContract.objects.create(client=self.client,
                                                               name='Descendant Geo Offer Contract',
                                                               parent=self.geo_buyer,
                                                               offer_data={'product_id': self.product.id})
        self.geo_offer = Offer.objects.get(name=self.geo_offer_contract.name)

        self.geo_lead = Lead.objects.create(
            campaign=self.campaign, offer=self.geo_offer, data={
                'lead_data': {'postal_code': '84202'}
            },
            sold_at=datetime.now(tz=pytz.UTC)
        )
        # Buyer Group Stage Setup
        self.buyer_group = BuyerGroup.objects.create(name='BuyerGroup')
        self.group_buyer = BuyerContract.objects.create(client=self.client,
                                                        name='Descendant Buyer Group Contract',
                                                        vertical=self.vertical, parent=self.buyer_contract,
                                                        buyer_group=self.buyer_group)
        self.group_offer_contract = OfferContract.objects.create(client=self.client,
                                                                 name='Descendant Group Offer Contract',
                                                                 parent=self.group_buyer,
                                                                 offer_data={'product_id': self.product.id})
        self.group_offer = Offer.objects.get(name=self.group_offer_contract.name)
        self.group_lead = Lead.objects.create(campaign=self.campaign, offer=self.group_offer,
                                              sold_at=datetime.now(tz=pytz.UTC), data={
                'lead_data': {'email': 'inbuyergroup@gmail.com'}
            })

        # Caps Stage Test setup
        self.caps_buyer = BuyerContract.objects.create(client=self.client, name='Descendant Caps Buyer',
                                                       vertical=self.vertical, rpl=2.00,
                                                       parent=self.buyer_contract, buyer_group=self.buyer_group)
        self.caps_offer_contract = OfferContract.objects.create(client=self.client,
                                                                name='Descendant Caps Offer Contract',
                                                                parent=self.caps_buyer,
                                                                offer_data={'product_id': self.product.id})
        self.caps_offer = Offer.objects.get(name=self.caps_offer_contract.name)
        self.caps_lead = Lead.objects.create(campaign=self.campaign, offer=self.caps_offer,
                                             sold_at=datetime.now(tz=pytz.UTC), data={
                'lead_data': {'email': 'inbuyergroup@gmail.com'}
            })

        self.caps_monthcap = MonthCap.objects.create(parent=self.caps_buyer.caps, date=datetime.now(tz=pytz.UTC),
                                                     limit=1)
        # Forms Stage Test Setup
        self.forms_buyer = BuyerContract.objects.create(client=self.client, name='Descendant Forms Buyer',
                                                        vertical=self.vertical, parent=self.buyer_contract)
        self.forms_offer_contract = OfferContract.objects.create(client=self.client,
                                                                 name='Descendant Forms Offer Contract',
                                                                 parent=self.forms_buyer,
                                                                 offer_data={'product_id': self.product.id})
        self.forms_offer = Offer.objects.get(name=self.forms_offer_contract.name)
        self.forms_lead = Lead.objects.create(campaign=self.campaign, offer=self.forms_offer,
                                              sold_at=datetime.now(tz=pytz.UTC), data={
                'lead_data': {
                    'succeed': False,
                    'weighted_guy': '4'
                }
            })
        base_boolean_field = form_models.BaseBooleanField.objects.create(
            name='should_fail',
            type='Checkbox',
            label='Should Fail',
            required=True
        )
        form_models.BooleanField.objects.create(
            form=self.forms_buyer.form,
            base_field=base_boolean_field,
            mapping='succeed',
            required=True
        )
        base_option_field = form_models.BaseOptionField.objects.create(
            type='select',
            name='weighted_guy',
            label='Weight Guy',
        )
        base_option = form_models.BaseOption.objects.create(
            field=base_option_field,
            label='base option',
            value='4',
            score=30
        )
        option_field = form_models.OptionField.objects.create(
            form=self.forms_buyer.form,
            base_field=base_option_field,
            mapping='weighted_guy',
            weight=1
        )
        form_models.Option.objects.create(
            field=option_field,
            base_option=base_option,
            score=30,
            mapping='weighted_guy'
        )

        self.forms_buyer.minimum_score = 50
        self.forms_buyer.save()

        self.pingback_lead = Lead.objects.create(campaign=self.campaign, offer=self.forms_offer,
                                                 sold_at=datetime.now(tz=pytz.UTC), data={})

        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        self.restart_stages_endpoint = '/api/restart-stages/'
        self.direct_submit_url = '/api/direct-submit/'
        self.lead_endpoint = '/api/leads/'
        self.custom_reason_mapping_url = '/api/reason-mapping-regex-piece/'
        self.lead_comment_endpoint = '/api/lead-comments/'
        self.bulk_lead_update_endpoint = '/api/bulk-update-leads/'

    def test_restart_stages(self):
        stage_controller = LeadStageController(
            self.lead, stages=lead_constants.INTERNAL_STAGE_ORDER, async_stages=None)
        successful, transactions = stage_controller.execute_stages()
        self.assertEqual(self.lead.reason.name, 'Internal Scrub')

        transaction_pks = self.lead.transaction_set.filter(
            status__in=[lead_constants.TRANSACTION_STATUS_FAILED]).values_list('pk', flat=True)

        data = {'lead': self.lead.pk, 'transactions': list(transaction_pks)}
        restart_stage_response = self.c.post(self.restart_stages_endpoint, data)

        self.assertEqual(len(restart_stage_response.json().get('transactions')), 2)

    def test_restart_stages_transaction_type(self):
        lead = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={
                'submit_data': {'email': 'myemail@gmail.com'},
                'lead_data': {'phone': 8011231234,
                              'email': 'myemail@gmail.com'}})

        # add channel to buyer and partner contract so all stages pass
        self.offer.contract.parent.channels.add(self.channel)
        partner = self.campaign.contract
        partner.channel = self.channel
        partner.save()

        stage_controller = LeadStageController(
            lead, stages=lead_constants.INTERNAL_SYNCHRONOUS_ORDER, async_stages=None)
        # run stages w/out a delivery - all synchronous stages should be successful
        successful, transactions = stage_controller.execute_stages()
        self.assertTrue(successful)

        # add delivery to contract, restart stages by passing 'deliveries' as type - no transaction pks
        base_delivery = BaseDelivery.objects.create(
            type='MockHttpPostDelivery',
            target='anything.com/api/submit/',
        )
        BuyerDelivery.objects.create(
            base_delivery=base_delivery,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract)

        data = {'lead': lead.pk, 'types': [lead_constants.TRANSACTION_DELIVERIES]}
        expected_response = [lead_constants.DELIVERIES[1]]
        restart_stages_response = self.c.post(self.restart_stages_endpoint, data)

        self.assertEqual(restart_stages_response.json().get('async_stages'), expected_response)

    def test_stage_ordering(self):
        expected = (
            lead_constants.GEOS,
            lead_constants.FORMS,
            lead_constants.SCORING,
            lead_constants.CHANNELS,
            lead_constants.DUPES,
            lead_constants.CAPS,
            lead_constants.BUYER_GROUP,
            lead_constants.SUPPRESSIONS,
            lead_constants.TEST_EMAIL,
            lead_constants.DELIVERIES,
            lead_constants.REVENUE,
            lead_constants.PING_BACK
        )

        self.assertEqual(expected, lead_constants.INTERNAL_STAGE_ORDER)

    def test_get_revenue(self):
        # Integration contract RPL
        self.integration_contract.rpl = Decimal(10.0)
        self.integration_contract.save()
        lead = Lead.objects.create(api_contract=self.integration_contract, campaign=self.campaign)
        revenue = lead.get_revenue()
        self.assertEqual(revenue, self.integration_contract.rpl)
        self.integration_contract.rpl = Decimal(0.00)
        self.integration_contract.save()

        # Integration Contract Search Payout
        parent_search = ParentSearch.objects.create(vertical=self.vertical, campaign=self.campaign)
        integration = LeadHoopApiIntegration.objects.create(
            name='fake integration',
            contract=self.integration_contract,
            search_url='www.fakesearch.com',
            submit_url='www.fakesearch.com',
            api_partner_code='fake',
            api_username='fake',
            api_password='fake', )
        lead.data['offer_hash'] = '1234'
        lead.data['parent_search'] = {'id': parent_search.id}
        lead.save()

        payout = '420.69'
        integration_search = LeadHoopIntegrationSearch.objects.create(
            integration=integration,
            parent=parent_search,
            lead=lead,
            status_code=200,
            raw_response='fake response',
            offer_hashes={'1234': 'bunch O\' fake data'},
            successful=True,
            data={'1234_payout': payout})

        revenue = lead.get_revenue()
        self.assertEqual(revenue, Decimal(payout))

        # Buyer contract RPL
        self.buyer_contract.rpl = Decimal(12.0)
        self.buyer_contract.save()
        revenue = self.lead.get_revenue()
        self.assertEqual(revenue, self.buyer_contract.inherited_rpl)

        self.buyer_contract.rpl = Decimal(0.00)
        self.buyer_contract.save()

    def test_calculate_rev_margin_payout(self):
        # Test before any metrics are set
        self.assertEqual(self.lead.revenue, Decimal(0.0))
        self.assertEqual(self.lead.payout, Decimal(0.0))
        self.assertEqual(self.lead.margin, Decimal(0.0))

        # Set metrics
        self.buyer_contract.rpl = Decimal(10.0)
        self.buyer_contract.save()
        revenue = self.lead.get_revenue()
        self.lead.revenue = revenue
        self.lead.calculate_rev_margin_payout()

        self.assertEqual(self.lead.revenue, Decimal(10.0))
        self.assertEqual(self.lead.payout, Decimal(7.5))
        self.assertEqual(self.lead.margin, Decimal(2.5))

    def test_custom_pricing_tier(self):
        # Test before any metrics are set
        self.assertEqual(self.lead.revenue, Decimal(0.0))
        self.assertEqual(self.lead.payout, Decimal(0.0))
        self.assertEqual(self.lead.margin, Decimal(0.0))

        # Update RPL
        self.buyer_contract.rpl = Decimal(175.0)
        self.buyer_contract.save()

        # Update Contract Relation
        self.contract_relation.pricing_tier_group = self.custom_tier_group
        self.contract_relation.save()

        # Set metrics
        revenue = self.lead.get_revenue()
        self.lead.revenue = revenue
        self.lead.calculate_rev_margin_payout()

        self.assertEqual(self.lead.revenue, Decimal(175.0))
        self.assertEqual(self.lead.payout, Decimal(75.0))
        self.assertEqual(self.lead.margin, Decimal(100.0))

    def test_internal_scrub_test_email_stage(self):
        stage = TestEmailStage()
        success, transaction = stage.process(self.lead.pk, str(uuid.uuid4()))
        self.assertEqual(transaction.get('status'),
                         lead_constants.TRANSACTION_STATUS_FAILED)

    def test_revenue_stage(self):
        # Test lead revenue, margin, payout with regular and custom pricing
        # tiers in revenue stage
        self.buyer_contract.rpl = Decimal(20.0)
        self.buyer_contract.save()

        # RevenueStage requires that the lead be sold to work
        self.lead.sold_at = datetime.now(tz=pytz.UTC)
        self.lead.save()

        # DeliveryTransaction is required for revenue stage to run
        group_uuid = str(uuid.uuid4())
        DeliveryTransaction.objects.create(
            type=lead_constants.TRANSACTION_DELIVERIES,
            status=lead_constants.TRANSACTION_STATUS_SUCCESS,
            group_uuid=group_uuid, lead=self.lead)

        rev_stage = RevenueStage(self.lead.pk, group_uuid)
        success, transaction = rev_stage.process(self.lead.pk, group_uuid, rev_stage.transactions)
        self.lead.refresh_from_db()

        self.assertEqual(self.lead.revenue, Decimal(20.0))
        self.assertEqual(self.lead.margin, Decimal(6.5))
        self.assertEqual(self.lead.payout, Decimal(13.5))

        # Update contract relation to have custom pricing tier
        self.contract_relation.pricing_tier_group = self.custom_tier_group
        self.contract_relation.save()

        # DeliveryTransaction is required for revenue stage to run
        group_uuid = str(uuid.uuid4())
        DeliveryTransaction.objects.create(
            type=lead_constants.TRANSACTION_DELIVERIES,
            status=lead_constants.TRANSACTION_STATUS_SUCCESS,
            group_uuid=group_uuid, lead=self.lead)

        success, transaction = rev_stage.process(self.lead.pk, group_uuid, rev_stage.transactions)
        self.lead.refresh_from_db()

        self.assertEqual(self.lead.revenue, Decimal(20.0))
        self.assertEqual(self.lead.margin, Decimal(5.0))
        self.assertEqual(self.lead.payout, Decimal(15.0))

        # add descendant buyer contract and assert we use it's RPL
        desc_buyer = BuyerContract.objects.create(client=self.client,
                                                  name='Descendant Buyer',
                                                  vertical=self.vertical,
                                                  parent=self.buyer_contract,
                                                  rpl=Decimal(9.98))
        desc_offer_contract = OfferContract.objects.create(client=self.client,
                                                           name='Descendant Offer Contract',
                                                           parent=desc_buyer,
                                                           offer_data={'product_id': self.product.id})
        desc_offer = Offer.objects.get(name=desc_offer_contract.name)

        new_lead = Lead.objects.create(
            campaign=self.campaign, offer=desc_offer, data={
                'submit_data': {'email': 'test@gmail.com'}},
            sold_at=datetime.now(tz=pytz.UTC))

        # DeliveryTransaction is required for revenue stage to run
        group_uuid = str(uuid.uuid4())
        DeliveryTransaction.objects.create(
            type=lead_constants.TRANSACTION_DELIVERIES,
            status=lead_constants.TRANSACTION_STATUS_SUCCESS,
            group_uuid=group_uuid, lead=new_lead)

        success, transaction = rev_stage.process(new_lead.pk, group_uuid, rev_stage.transactions)
        new_lead.refresh_from_db()

        self.assertEqual(float(new_lead.revenue), float(Decimal(9.98)))
        self.assertEqual(float(new_lead.margin), float(Decimal(7.48)))
        self.assertEqual(float(new_lead.payout), float(Decimal(2.5)))

    def test_geos_stage(self):
        stage = GeoStage()

        success, transaction = self.run_stage(stage, self.geo_lead.pk)

        self.assertFalse(success)
        # Update geo to pass stage
        self.geo_lead.data['lead_data']['postal_code'] = '84102'
        self.geo_lead.save()

        success, transaction = self.run_stage(stage, self.geo_lead.pk)
        self.assertTrue(success)

    def test_channel_stage(self):
        stage = ChannelStage()

        success, transaction = self.run_stage(stage, self.channel_lead.pk)

        self.assertFalse(success)
        # add channel to pass stage
        self.channel_buyer.channels.add(self.channel)
        self.partner_contract.channel = self.channel
        self.partner_contract.save()

        success, transaction = self.run_stage(stage, self.channel_lead.pk)
        self.assertTrue(success)

    def test_suppressions_stage(self):
        stage = SuppressionStage()

        self.contract_relation.suppressed = True
        self.contract_relation.save()

        success, transaction = self.run_stage(stage, self.lead.pk)
        self.assertFalse(success)

        self.contract_relation.suppressed = False
        self.contract_relation.save()

        success, transaction = self.run_stage(stage, self.lead.pk)
        self.assertTrue(success)

    def test_caps_stage(self):
        stage = CapStage()

        success, transaction = self.run_stage(stage, self.caps_lead.pk)
        self.assertFalse(success)

        self.caps_monthcap.limit = 2
        self.caps_monthcap.save()
        success, transaction = self.run_stage(stage, self.caps_lead.pk)
        self.assertTrue(success)

    def test_partner_caps_stage(self):
        stage = CapStage()

        # set buyer cap above threshold, assert caps is successful
        self.caps_monthcap.limit = 2
        self.caps_monthcap.save()
        success, exceptions = self.run_stage(stage, self.caps_lead.pk)
        self.assertTrue(success)

        # create partner monthcap, assert cap stage is unsuccessful
        partner_cap = self.caps_lead.campaign.contract.caps
        day_cap = MonthCap.objects.create(parent=partner_cap, date=datetime.now(tz=pytz.UTC), limit=0)

        success, exceptions = self.run_stage(stage, self.caps_lead.pk)
        self.assertFalse(success)

        day_cap.delete()

    def test_buyer_group_stage(self):
        stage = BuyerGroupStage()

        success, transaction = self.run_stage(stage, self.group_lead.pk)
        self.assertFalse(success)

        self.group_buyer.buyer_group = None
        self.group_buyer.save()

        success, transaction = self.run_stage(stage, self.group_lead.pk)
        self.assertTrue(success)

    def test_forms_stage(self):
        stage = FormStage()

        success, transaction = self.run_stage(stage, self.forms_lead.pk)
        self.assertFalse(success)

        self.forms_lead.data = {'lead_data': {'succeed': True}}
        self.forms_lead.save()

        success, transaction = self.run_stage(stage, self.forms_lead.pk)
        self.assertTrue(success)

    def test_score_stage(self):
        stage = ScoringStage()

        success, transaction = self.run_stage(stage, self.forms_lead.pk)
        self.assertFalse(success)

        self.forms_buyer.minimum_score = 20
        self.forms_buyer.save()

        success, transaction = self.run_stage(stage, self.forms_lead.pk)
        self.assertTrue(success)

    def test_pingback_stage(self):
        group_uuid = str(uuid.uuid4())
        DeliveryTransaction.objects.create(
            type=lead_constants.TRANSACTION_DELIVERIES,
            status=lead_constants.TRANSACTION_STATUS_SUCCESS,
            group_uuid=group_uuid, lead=self.pingback_lead)
        stage = PingBackStage(self.pingback_lead.pk, group_uuid)

        success, transaction = self.run_stage(stage, self.pingback_lead.pk, True, group_uuid)
        self.assertTrue(success)
        self.assertEqual(transaction['response'], str({'testing': True}))

    def test_revenue_stage_fails(self):
        buyer_contract = BuyerContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.client, name='Transaction Test', vertical=self.vertical, rpl=0.01)
        offer_contract = OfferContract.objects.create(client=self.client,
                                                      status=contract_constants.STATUS_ACTIVE,
                                                      name='Transaction Test',
                                                      parent=buyer_contract,
                                                      offer_data={'product_id': self.product.id})
        partner_contract = PartnerContract.objects.create(
            channel=self.channel,
            client=self.client, name='Transaction Test',
            pricing_tier_group=self.tier_j, vertical=self.vertical, ping_back_url='http://www.google.com',
            status=contract_constants.STATUS_ACTIVE,
            response_parser='TestMockResponseParser', preprocessor='MockPreprocessor')
        campaign = Campaign.objects.create(
            contract=partner_contract,
            name='Transaction Campaign',
            code='transaction')
        buyer_contract.channels.add(self.channel)

        post_data = {'offer_contract': offer_contract.id,
                     'email': 'notduplicatetestemail@gmail.com',
                     'postal_code': '84102',
                     'first_name': 'Sunny',
                     'last_name': 'Timmy',
                     'campaign': campaign.code,
                     'city': 'Salt Lake City',
                     'state': 'Utah'
                     }
        direct_submit_response = self.c.post(self.direct_submit_url, post_data).json()
        lead = Lead.objects.get(id=direct_submit_response['lead_id'])
        self.assertTrue(direct_submit_response['successful'])

        # DeliveryTransaction is required for revenue stage to run
        group_uuid = str(uuid.uuid4())
        DeliveryTransaction.objects.create(
            type=lead_constants.TRANSACTION_DELIVERIES,
            status=lead_constants.TRANSACTION_STATUS_SUCCESS,
            group_uuid=group_uuid, lead=lead)
        rev_stage = RevenueStage(lead.pk, group_uuid)
        success, transaction = rev_stage.process(lead.pk, group_uuid, rev_stage.transactions)
        expected_failed_response = 'Lead has a negative margin, Revenue: {} Payout: {} Margin: {}'.format(lead.revenue,
                                                                                                          lead.payout,
                                                                                                          lead.margin)
        self.assertFalse(success)
        self.assertEqual(transaction['response'], expected_failed_response)

    def test_transaction_reason_mapping(self):
        # create reason
        reason_url = '/api/reasons/'
        reason_data = {'name': 'successful lead delivery', 'description': 'successful lead delivery'}
        reason_response = self.c.post(reason_url, reason_data)
        self.assertEqual(reason_response.status_code, 201)

        delivery = BuyerDelivery.objects.create(
            base_delivery=self.base_delivery,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract
        )

        delivery_response = copy.deepcopy(delivery_constants.response)
        # create delivery transaction
        delivery_transaction = DeliveryTransaction.objects.create(
            group_uuid=str(uuid.uuid4()),
            status=lead_constants.TRANSACTION_STATUS_INITIALIZED,
            lead=self.lead,
            # making fake response for test purposes
            response=delivery_response
        )

        # create transaction reason mapping
        mapping_url = '/api/reason-mapping/'
        reason_pk = reason_response.json().get('id')
        mapping_data = {
            'reason': reason_pk,
            'base_delivery': self.base_delivery.pk
        }
        reason_mapping_response = self.c.post(mapping_url, mapping_data)
        self.assertEqual(reason_mapping_response.status_code, 201)

        # create regex pieces
        regex_url = '/api/regex-piece/'
        regex_data = {
            'regex_type': lead_constants.REGEX_VALUE_VARIABLE,
            'regex_pattern': 'this allows for data before the invariant part',
            'order': 1,
            'reason_mapping': reason_mapping_response.json().get('id')
        }
        regex_response_1 = self.c.post(regex_url, regex_data)
        self.assertEqual(regex_response_1.status_code, 201)

        regex_data = {
            'regex_type': lead_constants.REGEX_VALUE_INVARIANT,
            'regex_pattern': "'success': True",
            'order': 2,
            'reason_mapping': reason_mapping_response.json().get('id')
        }
        regex_response_2 = self.c.post(regex_url, regex_data)
        self.assertEqual(regex_response_2.status_code, 201)

        # test TransactionReasonMapping get_reason
        id = reason_mapping_response.json()['id']
        reason_mapping = ReasonMapping.objects.get(id=id)

        # assert that combined_regex is working properly
        pattern = '{}{}'.format('(.+)', re.escape("'success': True"))
        self.assertEqual(pattern, reason_mapping.combined_regex)

        reason, match = reason_mapping.get_reason(delivery_transaction.response)
        self.assertEqual(reason.name, reason_response.json().get('name'))

    def test_integration_reason_mapping(self):
        successful_reason = Reason.objects.create(
            name='Integration Lead Delivered successfully',
            description='Integration lead was successful'
        )

        base_delivery = BaseDelivery.objects.create(
            type='MockHttpPostDelivery',
            target='mywebsite.com/api/submit/',
        )
        integration_delivery = IntegrationDelivery.objects.create(
            base_delivery=base_delivery,
            response_parser='MockResponseParser',
            integration_contract=self.integration_contract
        )

        integration_delivery_response = copy.deepcopy(delivery_constants.response)
        # create delivery transaction
        delivery_transaction = DeliveryTransaction.objects.create(
            group_uuid=str(uuid.uuid4()),
            status=lead_constants.TRANSACTION_STATUS_INITIALIZED,
            lead=self.lead_secondary,
            # making fake response for test purposes
            response=integration_delivery_response
        )

        reason_mapping = ReasonMapping.objects.create(
            reason=successful_reason,
            base_delivery=integration_delivery.base_delivery
        )

        mapping_url = '/api/reason-mapping/'
        reason_pk = reason_mapping.pk
        mapping_data = {
            'reason': reason_pk,
            'base_delivery': integration_delivery.base_delivery.id
        }
        reason_mapping_response = self.c.post(mapping_url, mapping_data)
        self.assertEqual(reason_mapping_response.status_code, 201)

        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_INVARIANT,
                                  regex_pattern='success',
                                  reason_mapping=reason_mapping,
                                  order=1)  # 'success'

        reason_mapping.historic_deliveries()
        self.assertEqual('success', reason_mapping.combined_regex)
        self.assertTrue(Lead.objects.get(pk=delivery_transaction.lead.pk).reason)

    def test_historic_delivery_reason_mapping(self):
        # create leads
        successful_lead = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={'email': 'success@gmail.com'}
        )
        failed_lead = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={'email': 'failed@gmail.com'}
        )

        # create delivery transactions
        successful_response = copy.deepcopy(delivery_constants.response)
        successful_delivery = DeliveryTransaction.objects.create(
            group_uuid=str(uuid.uuid4()),
            status=lead_constants.TRANSACTION_STATUS_INITIALIZED,
            lead=successful_lead,
            # making fake response for test purposes
            response=successful_response
        )

        failed_response = copy.deepcopy(delivery_constants.response)
        failed_response.update({'success': False})
        failed_delivery = DeliveryTransaction.objects.create(
            group_uuid=str(uuid.uuid4()),
            status=lead_constants.TRANSACTION_STATUS_INITIALIZED,
            lead=failed_lead,
            # making fake response for test purposes
            response=failed_response
        )

        # check that leads do not have reasons
        self.assertFalse(successful_delivery.lead.reason)
        self.assertFalse(failed_delivery.lead.reason)

        # create buyer delivery
        base_delivery = BaseDelivery.objects.create(
            type='MockHttpPostDelivery',
            target='randomsite.com/api/submit/',
        )
        buyer_delivery = BuyerDelivery.objects.create(
            base_delivery=base_delivery,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract
        )

        # create reason
        successful_reason = Reason.objects.create(
            name='Successful Delivery', description='Lead was successfully delivered')
        failed_reason = Reason.objects.create(
            name='Failed Delivery', description='Lead was not accepted'
        )

        successful_mapping = ReasonMapping.objects.create(
            reason=successful_reason,
            base_delivery=base_delivery
        )
        failed_mapping = ReasonMapping.objects.create(
            reason=failed_reason,
            base_delivery=base_delivery
        )

        # create regex pieces that match success delivery response
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_VARIABLE,
                                  regex_pattern='success',
                                  reason_mapping=successful_mapping,
                                  order=1)  # '(.+)'
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_INVARIANT,
                                  regex_pattern='success',
                                  reason_mapping=successful_mapping,
                                  order=2)  # 'success'
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_VARIABLE,
                                  regex_pattern='success',
                                  reason_mapping=successful_mapping,
                                  order=3)  # '(.+)'
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_INVARIANT,
                                  regex_pattern='True',
                                  reason_mapping=successful_mapping,
                                  order=4)  # 'True'

        # check that regex built properly
        success_pattern = '{}{}{}{}'.format(lead_constants.REGEX_VALUE_VARIABLE,
                                            re.escape('success'),
                                            lead_constants.REGEX_VALUE_VARIABLE,
                                            re.escape('True'))
        self.assertEqual(successful_mapping.combined_regex, success_pattern)

        # create regex pieces that match failed delivery response
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_VARIABLE,
                                  regex_pattern='failed',
                                  reason_mapping=failed_mapping,
                                  order=1)  # '(.+)'
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_INVARIANT,
                                  regex_pattern='success',
                                  reason_mapping=failed_mapping,
                                  order=2)  # 'success'
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_VARIABLE,
                                  regex_pattern='failed',
                                  reason_mapping=failed_mapping,
                                  order=3)  # '(.+)'
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_INVARIANT,
                                  regex_pattern='False',
                                  reason_mapping=failed_mapping,
                                  order=4)  # 'False'

        # check that regex built properly
        failed_pattern = '{}{}{}{}'.format(lead_constants.REGEX_VALUE_VARIABLE,
                                           re.escape('success'),
                                           lead_constants.REGEX_VALUE_VARIABLE,
                                           re.escape('False'))
        self.assertEqual(failed_mapping.combined_regex, failed_pattern)

        # run historical deliveries to add reasons to leads
        successful_mapping.historic_deliveries()
        failed_mapping.historic_deliveries()

        self.assertTrue(Lead.objects.get(pk=successful_delivery.lead.pk).reason)
        self.assertTrue(Lead.objects.get(pk=failed_delivery.lead.pk).reason)

    def test_direct_submission_lead_stage_controller(self):
        mock_request_data = QueryDict('', mutable=True)
        postal = self.location_84102.code
        mock_request_data.update({'offer_contract': self.offer_contract.pk,
                                  'campaign': self.campaign.code,
                                  'email': 'testingemail@gmail.com',
                                  'postal_code': postal})
        request = MockRequest(data=mock_request_data, headers={})
        form = LeadDirectSubmissionForm(request.data)
        self.assertTrue(form.is_valid())
        controller = LeadCreationController(form=form, request=request,
                                            campaign=form.cleaned_data.get('campaign'))
        new_lead = Lead.objects.last()
        self.assertEqual(new_lead.offer, self.offer_contract.offer)
        lead_data = {'offer_contract': mock_request_data['offer_contract'],
                     'campaign': mock_request_data['campaign'],
                     'email': mock_request_data['email'],
                     'offer': self.offer_contract.offer.pk,
                     'postal_code': postal}
        self.assertEqual(new_lead.data['submit_data'], lead_data)
        self.assertEqual(controller.synchronous_stage_order, lead_constants.INTERNAL_SYNCHRONOUS_ORDER)
        self.assertEqual(controller.async_stage_order, lead_constants.INTERNAL_ASYNCHRONOUS_ORDER)

    # this test makes sure the serializer is returning the lead transaction_set correctly
    def test_transaction_type_serializer(self):
        delivery_transaction_lead = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={'email': 'transactiontype@gmail.com'}
        )
        delivery_transaction_response = copy.deepcopy(delivery_constants.response)
        base_delivery = BaseDelivery.objects.create(target='google.com', type='HttpPostDelivery')
        buyer_delivery = BuyerDelivery.objects.create(
            base_delivery=base_delivery, buyer_contract=self.buyer_contract, response_parser='proton')
        DeliveryTransaction.objects.create(
            group_uuid=str(uuid.uuid4()),
            status=lead_constants.TRANSACTION_STATUS_INITIALIZED,
            lead=delivery_transaction_lead,
            type='DeliveryTransaction',
            response=delivery_transaction_response,
            buyer_delivery=buyer_delivery
        )

        # Check that the serializer has a transaction_set, and the correct keys
        delivery_response = self.c.get('/api/leads/{}/'.format(delivery_transaction_lead.pk))
        lead_first_transaction = delivery_response.json().get('transaction_set')[0]
        self.assertEqual(lead_first_transaction.get('type'), 'DeliveryTransaction')
        self.assertTrue('response' in lead_first_transaction and 'request' in lead_first_transaction)

        # Check different type of transaction

        cap_transaction_lead = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={'email': 'captransaction@gmail.com'}
        )

        CapTransaction.objects.create(
            type='CapTransaction',
            lead=cap_transaction_lead, status=lead_constants.TRANSACTION_STATUS_INITIALIZED,
            group_uuid=str(uuid.uuid4()))

        cap_delivery_response = self.c.get('/api/leads/{}/'.format(cap_transaction_lead.pk))
        cap_first_transaction = cap_delivery_response.json().get('transaction_set')[0]
        self.assertEqual(cap_first_transaction.get('type'), 'CapTransaction')
        self.assertTrue('response' in cap_first_transaction)
        self.assertFalse('request' in cap_first_transaction)

    def test_reason_mapping_regex_piece_endpoint(self):
        reason = Reason.objects.create()
        base_delivery = BaseDelivery.objects.create(
            type='MockHttpPostDelivery',
            target='theinternet.com/api/submit/',
        )
        delivery = BuyerDelivery.objects.create(
            base_delivery=base_delivery,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract
        )

        correct_json = {
            "reason": Reason.objects.last().id,
            "base_delivery": BaseDelivery.objects.last().id,
            "regex": [
                {
                    "regex_type": "{}",
                    "regex_pattern": "django",
                    "order": 0
                },
                {
                    "regex_type": "{}",
                    "regex_pattern": "pies",
                    "order": 1
                }
            ]
        }

        type_missing_json = {
            "reason": Reason.objects.last().id,
            "base_delivery": BaseDelivery.objects.last().id,
            "regex": [
                {
                    "regex_type": "",
                    "regex_pattern": "django",
                    "order": 0
                },
                {
                    "regex_type": "{}",
                    "regex_pattern": "pies",
                    "order": 1
                }
            ]
        }

        pattern_missing_json = {
            "reason": Reason.objects.last().id,
            "base_delivery": BaseDelivery.objects.last().id,
            "regex": [
                {
                    "regex_type": "{}",
                    "order": 0
                },
                {
                    "regex_type": "{}",
                    "regex_pattern": "pies",
                    "order": 1
                }
            ]
        }

        correct_response = self.c.post(self.custom_reason_mapping_url, correct_json, content_type='application/json')
        type_missing_response = self.c.post(self.custom_reason_mapping_url, type_missing_json,
                                            content_type='application/json')
        pattern_missing_response = self.c.post(self.custom_reason_mapping_url, pattern_missing_json,
                                               content_type='application/json')

        mapping = RegexPiece.objects.filter(reason_mapping=ReasonMapping.objects.last())

        correct_json_response = {
            "id": mapping[0].reason_mapping.id,
            "regex_pieces": [
                {
                    "id": mapping[0].id,
                    "regex_type": "{}",
                    "regex_pattern": "django",
                    "order": mapping[0].order,
                    "reason_mapping": mapping[0].reason_mapping.id
                },
                {
                    "id": mapping[1].id,
                    "regex_type": "{}",
                    "regex_pattern": "pies",
                    "order": mapping[1].order,
                    "reason_mapping": mapping[1].reason_mapping.id
                }
            ],
            "reason": ReasonMapping.objects.last().reason.id,
            "base_delivery": ReasonMapping.objects.last().base_delivery.id
        }

        type_missing_json_response = {
            "regex": [
                "regex_type",
                "This field is required."
            ]
        }

        pattern_missing_json_response = {
            "regex": [
                "regex_pattern",
                "This field is required."
            ]
        }

        self.assertEqual(correct_response.json(), correct_json_response)
        self.assertEqual(type_missing_response.json(), type_missing_json_response)
        self.assertEqual(pattern_missing_response.json(), pattern_missing_json_response)

        order_type_not_unique_json = {
            "reason": Reason.objects.last().id,
            "base_delivery": BaseDelivery.objects.last().id,
            "regex": [
                {
                    "regex_type": "{}",
                    "regex_pattern": "django",
                    "order": 0
                },
                {
                    "regex_type": "{}",
                    "regex_pattern": "pies",
                    "order": 0
                }
            ]
        }

        order_type_not_unique_response = self.c.post(self.custom_reason_mapping_url, order_type_not_unique_json,
                                                     content_type='application/json')
        self.assertEqual(order_type_not_unique_response.status_code, 409)

    def test_lookup_by_phone_endpoint(self):
        phone_lookup_url = '/api/lookup-by-phone/'
        fusion_file_id = 42069
        response = self.c.get(path=phone_lookup_url,
                              data={'phone': 8011231234, 'fusion_file_id': fusion_file_id}).json()
        correct_response = {
            'created_at': self.lead.created_at.strftime('%Y-%m-%d %H:%M:%S%z'),
            'lead_id': self.lead.id,
            'client_slug': self.client.slug,
            'lead_sold': bool(self.lead.sold_at),
            'offer_contract_id': self.offer_contract.id,
            'product_group': self.lead.offer.product.product_group_id,
            'email': self.lead.lead_data.get('email'),
        }

        self.assertEqual(response, correct_response)

        self.lead.refresh_from_db()
        self.assertEqual(self.lead.data.get('fusion_file_id'), fusion_file_id)

    def test_direct_submit_lead_creation_controller(self):
        # self.partner_contract and self.buyer_contract
        # must be related to self.channel for this test
        self.partner_contract.channel = self.channel
        self.buyer_contract.channels.add(self.channel)
        self.partner_contract.save()
        self.buyer_contract.save()

        first_name_base_field = form_models.BaseTextField.objects.create(type='FIELD_TYPE_TEXT',
                                                                         name='first_name',
                                                                         label='FirstName',
                                                                         required=True)
        last_name_base_field = form_models.BaseTextField.objects.create(type='FIELD_TYPE_TEXT',
                                                                        name='last_name',
                                                                        label='LastName',
                                                                        required=True)
        city_base_field = form_models.BaseTextField.objects.create(type='FIELD_TYPE_TEXT',
                                                                   name='city',
                                                                   label='City',
                                                                   required=True)
        state_base_field = form_models.BaseTextField.objects.create(type='FIELD_TYPE_TEXT',
                                                                    name='state',
                                                                    label='State',
                                                                    required=True)
        first_name_field = form_models.TextField.objects.create(form=self.buyer_contract.form,
                                                                label=first_name_base_field.label,
                                                                mapping='FirstName',
                                                                order=0,
                                                                base_field=first_name_base_field)
        last_name_field = form_models.TextField.objects.create(form=self.buyer_contract.form,
                                                               label=last_name_base_field.label,
                                                               mapping='LastName',
                                                               order=0,
                                                               base_field=last_name_base_field)
        city = form_models.TextField.objects.create(form=self.buyer_contract.form,
                                                    label=city_base_field.label,
                                                    mapping='City',
                                                    order=0,
                                                    base_field=city_base_field)
        state = form_models.TextField.objects.create(form=self.buyer_contract.form,
                                                     label=state_base_field.label,
                                                     mapping='State',
                                                     order=0,
                                                     base_field=state_base_field)

        post_data = {'offer_contract': self.offer_contract.pk,
                     'email': 'mygmail@gmail.com',
                     'postal_code': '84102',
                     'first_name': 'Sunny',
                     'last_name': 'Timmy',
                     'campaign': self.campaign.code,
                     'city': 'Salt Lake City',
                     'state': 'Utah'
                     }
        direct_submit_response = self.c.post(self.direct_submit_url, post_data)
        expected_response = {"lead_id": Lead.objects.last().pk,
                             "successful": True,
                             "transactions": []}
        self.assertEqual(direct_submit_response.json(), expected_response)
        self.buyer_contract.channels.remove(self.channel)
        self.partner_contract.channel = None
        self.buyer_contract.save()
        self.partner_contract.save()

    def test_failed_delivery_lead_reason_(self):
        base_delivery = BaseDelivery.objects.create(target='https://www.literally-doesnt-matter.com/',
                                                    type='MockHttpPostDelivery')
        BuyerDelivery.objects.create(base_delivery=base_delivery, buyer_contract=self.buyer_contract,
                                     response_parser='MockResponseTestingParser', preprocessor='MockPreprocessor')
        reason = Reason.objects.create(name="Light Blue Hydroflask")
        reason_mapping = ReasonMapping.objects.create(reason=reason, base_delivery=base_delivery)
        reason1 = Reason.objects.create(name="Damnit")
        reason_mapping1 = ReasonMapping.objects.create(reason=reason1, base_delivery=base_delivery)
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_INVARIANT, regex_pattern='Success',
                                  reason_mapping=reason_mapping, order=0)
        RegexPiece.objects.create(regex_type=lead_constants.REGEX_VALUE_INVARIANT,
                                  regex_pattern='Success',
                                  reason_mapping=reason_mapping1, order=0)
        group_id = str(uuid.uuid4())
        stage = DeliveryStage(self.lead.pk, group_id)
        stage.process(self.lead.pk, group_id, stage.transactions)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.reason, reason1)

    def test_archived_deliveries(self):
        buyer_contract = BuyerContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.client, name='Archived Test', vertical=self.vertical)
        offer_contract = OfferContract.objects.create(client=self.client,
                                                      name='Archived Offer Contract',
                                                      parent=buyer_contract,
                                                      offer_data={'product_id': self.product.id})
        offer = Offer.objects.get(name=offer_contract.name)
        lead = Lead.objects.create(offer=offer, data={'lead_data': {'email': 'testguy@gmail.com'}})
        base_delivery = BaseDelivery.objects.create(target='https://www.testing.com/',
                                                    type='MockHttpPostDelivery')
        BuyerDelivery.objects.create(base_delivery=base_delivery, buyer_contract=self.buyer_contract,
                                     response_parser='MockResponseTestingParser', preprocessor='MockPreprocessor',
                                     archived=True)
        group_id = str(uuid.uuid4())
        stage = DeliveryStage(lead.pk, group_id)
        successful, exception = stage.process(lead.pk, group_id, stage.transactions)
        self.assertFalse(successful)
        self.assertEqual(exception, {'deliveries': 'No deliveries found for this contract or it\'s ancestors'})

    def test_duplicate_stage(self):
        email = self.lead_secondary.lead_data.get('email')
        duplicate = Lead.objects.create(offer=self.lead_secondary.offer, data={'lead_data': {'email': email}})

        successful, exception = DuplicateStage.process(duplicate.pk, str(uuid.uuid4()))

        self.assertFalse(successful)

    def test_uuids(self):
        direct_submit_data = {
            'offer_contract': self.offer_contract.pk,
            'email': 'mygmail@gmail.com',
            'postal_code': '84102',
            'first_name': 'Sunny',
            'last_name': 'Timmy',
            'campaign': self.campaign.code,
            'city': 'Salt Lake City',
            'state': 'Utah'
        }
        direct_submit_response = self.c.post(self.direct_submit_url, direct_submit_data)
        lead_pk = direct_submit_response.json().get('lead_id')
        transaction_pks = [transaction.get('id') for transaction in direct_submit_response.json().get('transactions')]

        # add channel to fix broken stages
        self.partner_contract.channel = self.channel
        self.buyer_contract.channels.add(self.channel)
        self.partner_contract.save()
        self.buyer_contract.save()

        # restart stages
        restart_stages_data = {'lead': lead_pk, 'transactions': transaction_pks}
        restart_stages_response = self.c.post(self.restart_stages_endpoint, restart_stages_data)

        lead_response = self.c.get(f'{self.lead_endpoint}{lead_pk}/').json()
        active_uuid = lead_response.get('active_uuid')
        all_uuids = lead_response.get('all_uuids')

        self.assertEqual(active_uuid, restart_stages_response.json().get('transaction_group_uuid'))
        direct_submit_uuid = direct_submit_response.json().get('transactions')[0].get('group_uuid')
        restart_stages_uuid = restart_stages_response.json().get('transaction_group_uuid')
        expected_all_uuids = sorted([direct_submit_uuid, restart_stages_uuid])
        self.assertEqual(sorted(all_uuids), expected_all_uuids)

        # cleanup
        self.buyer_contract.channels.remove(self.channel)
        self.partner_contract.channel = None
        self.buyer_contract.save()
        self.partner_contract.save()

    def test_lead_fusion_slug(self):
        organization = Organization.objects.first()
        organization.fusion_slug = 'testing-slug'
        organization.save()
        current_user_response = self.c.get('/api/current-user/')
        self.assertEqual(current_user_response.json().get('organization').get('fusion_slug'), 'testing-slug')
        leads_response = self.c.get('/api/leads/{}/'.format(self.lead.pk), content_type="application/json")
        self.assertEqual(leads_response.json().get('fusion_url'),
                         'https://fusion.neutroninteractive.com/testing-slug/files/10/')

    def test_historical_deliveries_reason_mapping_create(self):
        """
        Checks that `historic_deliveries()` runs properly on the ReasonMappingRegexPieceView
        """
        lead = Lead.objects.create(
            campaign=self.campaign, offer=self.offer, data={
                'submit_data': {'email': 'hello@contract.com'},
                'lead_data': {'email': 'hello@contract.com'}})

        delivery = DeliveryTransaction.objects.create(
            request={}, response=delivery_constants.mock_response, lead=lead)

        reason = Reason.objects.create(name='Testing', description='Lead was a test')

        reason_mapping_json = {
            "reason": reason.id,
            "base_delivery": self.base_delivery.id,
            "regex": [
                {
                    "regex_type": "{}",
                    "regex_pattern": "testing",
                    "order": 0
                }
            ]
        }

        # def historic_deliveries gets called here and will associated newly created reason mapping to old lead
        reason_mapping_response = self.c.post(
            self.custom_reason_mapping_url,
            reason_mapping_json,
            content_type='application/json')

        lead.refresh_from_db()

        self.assertEqual(lead.reason.pk, reason.pk)

    def test_paused_direct_submit(self):
        # Set Status to Paused and then attempt direct submit, should receive two form errors on campaign and offer_contract
        self.offer_contract.status = contract_constants.STATUS_PAUSED
        self.offer_contract.save()
        self.partner_contract.status = contract_constants.STATUS_PAUSED
        self.partner_contract.save()

        response = self.c.post(self.direct_submit_url,
                               {"offer_contract": self.offer_contract.pk, "campaign": self.campaign.code,
                                "email": "paused_contract@gmail.com", "postal_code": self.location_84102.code})
        self.assertEqual(response.status_code, 400)
        expected_errors = {
            'offer_contract': ['Select a valid choice. That choice is not one of the available choices.'],
            'campaign': ['Select a valid choice. That choice is not one of the available choices.']}
        self.assertEqual(response.json(), expected_errors)

        # Revert status changes to contracts
        self.offer_contract.status = contract_constants.STATUS_ACTIVE
        self.offer_contract.save()
        self.partner_contract.status = contract_constants.STATUS_ACTIVE
        self.partner_contract.save()

    def set_revenue(self, lead, revenue):
        expected_revenue = revenue
        lead.revenue = expected_revenue
        expected_payout = lead.calculate_payout()
        expected_margin = lead.revenue - expected_payout
        lead.save()

        self.assertEqual(lead.revenue, expected_revenue)
        self.assertEqual(lead.payout, expected_payout)
        self.assertEqual(lead.margin, expected_margin)

    def test_recalculate_revenue(self):
        """
        Test `recalculate_revenue` pre_save signal
        """
        self.assertFalse(self.lead.revenue)
        self.assertFalse(self.lead.payout)
        self.assertFalse(self.lead.margin)

        self.set_revenue(self.lead, 10)
        self.set_revenue(self.lead, 0)

    def test_lead_reattribute_payout(self):
        """
        Test `lead_reattribute_payout` signal
        """
        new_campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='New Guy',
            code='new_guy')

        self.assertEqual(self.lead.payout, 0)
        self.assertEqual(self.lead.margin, 0)
        self.lead.campaign = new_campaign
        self.lead.save()
        self.assertEqual(self.lead.payout, 2.50)
        self.assertEqual(self.lead.margin, -2.50)

        self.lead.offer = self.caps_offer
        self.assertEqual(self.lead.revenue, 0)
        self.lead.save()
        self.assertEqual(self.lead.revenue, self.caps_buyer.rpl)

    def test_returned_lead(self):
        """
        Test `returned_lead` pre_save signal
        Should set sold_at to null if returned_at set
        """
        lead = Lead.objects.create(campaign=self.campaign, offer=self.forms_offer,
                                   sold_at=datetime.now(tz=pytz.UTC), data={
                'lead_data': {}
            })
        current_time = datetime.now(tz=pytz.UTC)
        lead.returned_at = current_time
        lead.save()
        self.assertEqual(lead.returned_at, current_time)
        self.assertFalse(lead.sold_at)

    def test_set_lead_exception(self):
        lead_data = {
            "returned_at": datetime.now(tz=pytz.UTC),
            "sold_at": datetime.now(tz=pytz.UTC)
        }
        response = self.c.patch('{}{}/'.format(self.lead_endpoint, self.lead.id), data=lead_data,
                                content_type="application/json")
        self.assertEqual(lead_exceptions.MultipleDateSet().detail, response.json()['detail'])

    def test_lead_comment(self):
        comment_data = {
            "description": 'lead comment guy',
            "lead": self.lead.id,
            "created_by": self.user.id
        }
        response = self.c.post(self.lead_comment_endpoint, comment_data)
        self.assertEqual(response.json()['created_by_data'],
                         {'id': self.user.id, 'name': '{} {}'.format(self.user.first_name, self.user.last_name)})

    def test_bulk_lead_update_endpoint(self):
        # Tests multiple different use cases for the Bulk Lead Update Endpoint

        # Validate a form error is returned if offer does not exist
        bulk_update_data = {
            "leads": [self.lead.id, self.lead_secondary.id],
            "field": "offer",
            "value": "1000000"
        }
        error_response = self.c.post(self.bulk_lead_update_endpoint, bulk_update_data).json()
        self.assertEqual({'value': ['A offer with that id does not exist']}, error_response)

        bulk_update_data.update({"value": "test"})
        bad_val_response = self.c.post(self.bulk_lead_update_endpoint, bulk_update_data).json()
        expected_bad_val_response = {'value': ['Field: `offer` expects an id but got value: `test`']}
        self.assertEqual(expected_bad_val_response, bad_val_response)

        bulk_update_data.update({"value": self.offer_secondary.id})
        # Make sure the lead doesn't have offer_secondary's id on it.
        self.assertNotEqual(self.lead.offer.id, self.offer_secondary.id)

        # Bulk Update Offer
        response = self.c.post(self.bulk_lead_update_endpoint, bulk_update_data).json()
        expected_response = {'leads': [self.lead.id, self.lead_secondary.id], 'field': 'offer',
                             'value': self.offer_secondary.id}
        self.assertEqual(response, expected_response)

        # Bulk Update revenue on lead and make sure payout gets set if revenue set
        bulk_update_data.update({"field": 'revenue', "value": 3})
        update_revenue_response = self.c.post(self.bulk_lead_update_endpoint, bulk_update_data).json()
        expected_revenue_response = {'leads': [self.lead.id, self.lead_secondary.id], 'field': 'revenue', 'value': 3.0}
        self.assertEqual(update_revenue_response, expected_revenue_response)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.revenue, 3)

        Lead.objects.filter(id__in=[self.lead.id, self.lead_secondary.id]).update(returned_at=datetime.now(tz=pytz.UTC))

        # Test that setting sold at will set returned_at to None
        current_time = datetime.now(tz=pytz.UTC)
        bulk_update_data.update({"field": 'sold_at', "value": current_time})
        self.c.post(self.bulk_lead_update_endpoint, bulk_update_data).json()
        self.lead.refresh_from_db()
        self.assertIsNone(self.lead.returned_at)
        self.assertEqual(current_time, self.lead.sold_at)

        # Reset lead to state before test
        self.lead.offer = self.offer
        self.lead.revenue = 0
        self.lead.sold_at = None
        self.lead.save()

    def test_formatted_offer_endpoint(self):
        campus = Campus.objects.create(name='My campus', brand=self.brand)
        edu_product = EducationProduct.objects.create(name='EDU Product',
                                                      short_description='testing',
                                                      product_group=campus)
        offer = self.offer_contract.offer
        # updating product for this test
        prev_product = offer.product
        offer.product = edu_product
        offer.save()
        formatted_offer_endpoint = '/api/formatted-offer/'
        response = self.c.get(formatted_offer_endpoint, data={'offer_contract': self.offer_contract.pk})

        self.assertEqual(response.json().get('id'), self.offer_contract.offer.product.product_group.brand.id)
        self.assertEqual(response.json().get('product_groups')[0]['id'], campus.id)

        # reverting product change
        offer.product = prev_product
        offer.save()

    @staticmethod
    def run_stage(stage, lead_pk, is_async=False, group_uuid=None):
        if not is_async:
            group_uuid = str(uuid.uuid4())
            DeliveryTransaction.objects.create(
                type=lead_constants.TRANSACTION_DELIVERIES,
                status=lead_constants.TRANSACTION_STATUS_SUCCESS,
                group_uuid=group_uuid)
            return stage.process(lead_pk, group_uuid)
        return stage.process(lead_pk, group_uuid, stage.transactions)
