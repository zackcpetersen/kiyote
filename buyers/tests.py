from datetime import datetime

import pytz
from django_tenants.test.cases import TenantTestCase

from accounts.models import User
from buyers.models import BuyerContract, Offer
from caps.models import MonthCap, DayCap
from clients.models import Client
from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from leads.models import Lead
from partners.models import Campaign
from partners.models import PartnerContract
from products.models import Product


class BuyerContractSuppressionTest(TenantTestCase):
    def setUp(self):
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(buyer_contract=self.buyer_contract_parent,
                                                                 partner_contract=self.partner_contract_parent,
                                                                 suppressed=True)

    def test_is_suppressed(self):
        """
        Test BuyerContractSuppressionMixin.is_suppressed
        """
        self.assertTrue(self.buyer_contract_parent.is_suppressed(
            self.partner_contract_parent))


class BuyerContractCapsTest(TenantTestCase):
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
            contract=self.partner_contract, name='Operation Quarantine Get-Swole', code='get-swole')

        # Create Product
        self.product = Product.objects.create(name='Quarantine Muscle Egg')

        # Create Offer object
        self.offer_capped = Offer.objects.create(
            name='Capped Swole Delivery To Your Door',
            contract=self.buyer_contract,
            product=self.product)

        self.month_date = datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=pytz.UTC)
        self.day_date = datetime(2020, 3, 31, 20, 26, 0, 0, tzinfo=pytz.UTC)

        self.month_cap = MonthCap.objects.create(
            parent=self.buyer_contract.caps, date=self.month_date.date(),
            limit=5)

        self.day_cap = DayCap.objects.create(parent=self.buyer_contract.caps, date=self.day_date.date(), limit=5)

        # create user
        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack', last_name='test',
                                             password='test')

    def test_caps_before_limit(self):
        # month_cap_is_capped
        self.assertEqual(self.buyer_contract.month_cap_is_capped(self.month_date.date())[0], False)
        # day_cap_is_capped
        self.assertEqual(self.buyer_contract.day_cap_is_capped(self.day_date.date())[0], False)
        # month_cap_leads_count
        self.assertEqual(self.buyer_contract.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date.date())), 0)
        # day_cap_leads_count
        self.assertEqual(self.buyer_contract.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date.date())), 0)

    def test_caps_after_limit(self):
        for i in range(1, 6):
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_capped,
                data={'email': 'capped_lead_{}@gmail.com'.format(i)})

        for lead in Lead.objects.filter(campaign=self.campaign, offer=self.offer_capped):
            lead.created_at = self.day_date
            lead.save()

        # month_cap_is_capped
        self.assertEqual(self.buyer_contract.month_cap_is_capped(self.month_date.date())[0], True)
        # day_cap_is_capped
        self.assertEqual(self.buyer_contract.day_cap_is_capped(self.day_date.date())[0], True)
        # month_cap_leads_count
        self.assertEqual(self.buyer_contract.month_cap_leads_count(
            MonthCap.objects.get(date=self.month_date.date())), 5)
        # day_cap_leads_count
        self.assertEqual(self.buyer_contract.day_cap_leads_count(
            DayCap.objects.get(date=self.day_date.date())), 5)
        # lead_count_by_month_queryset
        self.assertEqual(self.buyer_contract.lead_count_by_month_queryset(1)[0]['leads'], 5)
        # lead_count_by_day_queryset
        self.assertEqual(self.buyer_contract.lead_count_by_day_queryset(1)[0]['leads'], 5)
