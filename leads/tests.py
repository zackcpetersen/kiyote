from decimal import Decimal

from django_tenants.test.cases import TenantTestCase

from buyers.models import BuyerContract, Offer
from caps.models import Caps
from clients.models import Client
from contracts.models import ContractRelation
from leads.models import Lead
from partners.constants import PRICINGTIER_ABSOLUTE
from partners.models import Campaign, PartnerContract, PricingTier, PricingTierGroup
from products.models import Product


class LeadRevenueTests(TenantTestCase):
    def setUp(self):
        # Create Clients
        self.client = Client.objects.create(name='Powerlifting Gyms Utah',
                                            slug='powerlifting-gym-utah')

        # Create BuyerContracts
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms')

        # Create Pricing Tier Group
        self.tier_j = PricingTierGroup.objects.create(name='Tier J')

        # Create Pricing Tiers for Tier J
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

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads United', pricing_tier_group=self.tier_j)

        # Create Campaign object
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='Operation Quarantine Get-Swole',
            code='get-swole')

        # Create Product
        self.product = Product.objects.create(name='Quarantine Muscle Egg')

        # Create Offers
        self.offer = Offer.objects.create(
            name='Swole Delivery To Your Utah Door',
            contract=self.buyer_contract,
            product=self.product)

        # Create Lead
        self.lead = Lead.objects.create(campaign=self.campaign, offer=self.offer)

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

        # Create Pricing Tier Group
        self.custom_tier_group = PricingTierGroup.objects.create(name='CustomTier')

        # Create Pricing Tiers for Tier J
        self.zero_one_hundred = PricingTier.objects.create(
            pricing_tier_group=self.custom_tier_group,
            lower_bound=Decimal(0.0),
            upper_bound=Decimal(99.99),
            payout=Decimal(25.0),
            payout_type=PRICINGTIER_ABSOLUTE)
        self.one_hundred_two_hundred = PricingTier.objects.create(
            pricing_tier_group=self.custom_tier_group,
            lower_bound=Decimal(100.0),
            upper_bound=Decimal(199.99),
            payout=Decimal(75.0),
            payout_type=PRICINGTIER_ABSOLUTE)

        # Create Caps (so contract relation is happy)
        self.caps = Caps.objects.create()

        # Create Contract Relation
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
            pricing_tier_group=self.custom_tier_group,
            caps=self.caps)

        # Set metrics
        self.lead.calculate_rev_margin_payout()

        self.assertEqual(self.lead.revenue, Decimal(175.0))
        self.assertEqual(self.lead.payout, Decimal(75.0))
        self.assertEqual(self.lead.margin, Decimal(100.0))
