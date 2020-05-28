import uuid
from datetime import datetime
from decimal import Decimal

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer
from caps.models import Caps
from clients.models import Client
from contracts.models import ContractRelation
from leads import constants as lead_constants
from leads.models import Lead
from leads.stages import RevenueStage
from partners.constants import PRICINGTIER_ABSOLUTE
from partners.models import Campaign, PartnerContract, PricingTier, PricingTierGroup
from products.models.core_models import Brand, Product, ProductGroup


class LeadTests(TenantTestCase):
    def setUp(self):
        # Create Clients
        self.client = Client.objects.create(name='Powerlifting Gyms Utah',
                                            slug='powerlifting-gym-utah')

        # Create BuyerContracts
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms')

        # Create Tier J
        self.tier_j = PricingTierGroup.objects.create(name='Tier J')

        self.zero_to_ten = PricingTier.objects.create(
            pricing_tier_group=self.tier_j,
            lower_bound=Decimal(0.0),
            upper_bound=Decimal(9.99),
            payout=Decimal(2.5),
            payout_type=PRICINGTIER_ABSOLUTE)
        self.ten_to_nineteen = PricingTier.objects.create(
            pricing_tier_group=self.tier_j,
            lower_bound=Decimal(10.0),
            upper_bound=Decimal(18.99),
            payout=Decimal(7.5),
            payout_type=PRICINGTIER_ABSOLUTE)
        self.nineteen_to_twenty_five = PricingTier.objects.create(
            pricing_tier_group=self.tier_j,
            lower_bound=Decimal(19.0),
            upper_bound=Decimal(25.99),
            payout=Decimal(13.5),
            payout_type=PRICINGTIER_ABSOLUTE)

        # Create Custom Pricing Tier Group
        self.custom_tier_group = PricingTierGroup.objects.create(name='CustomTier')

        self.zero_one_hundred = PricingTier.objects.create(
            pricing_tier_group=self.custom_tier_group,
            lower_bound=Decimal(0.0),
            upper_bound=Decimal(99.99),
            payout=Decimal(15.0),
            payout_type=PRICINGTIER_ABSOLUTE)
        self.one_hundred_two_hundred = PricingTier.objects.create(
            pricing_tier_group=self.custom_tier_group,
            lower_bound=Decimal(100.0),
            upper_bound=Decimal(199.99),
            payout=Decimal(75.0),
            payout_type=PRICINGTIER_ABSOLUTE)

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads United', pricing_tier_group=self.tier_j)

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
            brand=self.brand, vertical='solar', created_at=datetime.now(),
            updated_at=datetime.now())
        self.product = Product.objects.create(name='Quarantine Muscle Egg',
                                              short_description='testing',
                                              product_group=self.product_group)

        # Create Offers
        self.offer = Offer.objects.create(
            name='Swole Delivery To Your Utah Door',
            contract=self.buyer_contract,
            product=self.product)

        self.lead = Lead.objects.create(campaign=self.campaign, offer=self.offer)

        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test')

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_calculate_rev_margin_payout(self):
        # Test before any metrics are set
        self.assertEqual(self.lead.revenue, Decimal(0.0))
        self.assertEqual(self.lead.payout, Decimal(0.0))
        self.assertEqual(self.lead.margin, Decimal(0.0))

        # Set metrics
        self.buyer_contract.rpl = Decimal(10.0)
        self.buyer_contract.save()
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
        self.lead.calculate_rev_margin_payout()

        self.assertEqual(self.lead.revenue, Decimal(175.0))
        self.assertEqual(self.lead.payout, Decimal(75.0))
        self.assertEqual(self.lead.margin, Decimal(100.0))

    def test_revenue_stage(self):
        # Test lead revenue, margin, payout with regular and custom pricing
        # tiers in revenue stage

        buyer_contract_url = '/api/buyers/{}/'.format(self.buyer_contract.pk)
        update_data = self.c.get(buyer_contract_url).json()
        update_data.update({'rpl': Decimal(20.0)})
        patch_response = self.c.patch(
            buyer_contract_url,
            content_type='application/json',
            data=update_data
        )
        self.assertEqual(patch_response.json().get('rpl'), '20.00')

        # RevenueStage requires that the lead be sold to work
        self.lead.sold_at = datetime.now(tz=pytz.UTC)
        self.lead.save()

        rev_stage = self.get_rev_stage()
        success, transaction = rev_stage.process()
        self.lead = transaction.lead  # need to manually set the lead here or the metrics don't populate

        self.assertEqual(self.lead.revenue, Decimal(20.0))
        self.assertEqual(self.lead.margin, Decimal(6.5))
        self.assertEqual(self.lead.payout, Decimal(13.5))

        # Update contract relation to have custom pricing tier
        contract_relation_url = "{}{}/".format('/api/contract-relations/',
                                               self.contract_relation.pk)
        update_data = self.c.get(contract_relation_url).json()
        update_data.update({'pricing_tier_group': self.custom_tier_group.pk})
        patch_response = self.c.patch(contract_relation_url,
                     content_type='application/json',
                     data=update_data)
        self.assertEqual(patch_response.json()['pricing_tier_group'],
                         self.custom_tier_group.pk)

        success, transaction = rev_stage.process()
        self.lead = transaction.lead

        self.assertEqual(self.lead.revenue, Decimal(20.0))
        self.assertEqual(self.lead.margin, Decimal(5.0))
        self.assertEqual(self.lead.payout, Decimal(15.0))

    def get_rev_stage(self):
        revenue = lead_constants.TRANSACTION_REVENUE

        for stage_name, stage_description, stage_class_name in lead_constants.INTERNAL_SCRUB_ORDER:
            if stage_name == revenue:
                return eval(stage_class_name)(self.lead.pk, str(uuid.uuid4()))
