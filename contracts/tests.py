from datetime import datetime, date
from decimal import Decimal

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer
from caps.models import MonthCap, DayCap, Caps
from clients.models import Client
from clients.models import Client as ClientModel
from contracts.constants import calendar
from contracts.models import ContractRelation
from leads.models import Lead
from partners.models import Campaign, PartnerContract, PricingTierGroup, PricingTier
from products.models import Product


class ContractRelationSuppressionTest(TenantTestCase):
    def setUp(self):
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(client=self.client,
                                                                  name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(client=self.client,
                                                                      name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract_parent,
            partner_contract=self.partner_contract_parent,
            suppressed=False)
        self.user = User.objects.create_user(email='test@gmail.com', first_name='zack',
                                             last_name='test', password='test')

    def test_update_contract_relation_suppression(self):
        """
        Test PartnerSuppressionViewSet to update suppressions
        """
        self.c = TenantClient(self.tenant)
        self.login_response = self.c.post('/api/accounts/login/', data={
            'username': 'test@gmail.com', 'password': 'test'
        })
        self.key = self.login_response.json()['key']

        add_suppression = self.contract_relation_response(True)
        self.assertEqual(add_suppression, {
            'id': 1,
            'buyer_contract': 1,
            'partner_contract': 1,
            'suppressed': True,
            'caps': 4,
            'pricing_tier_group': None
        })

        remove_suppression = self.contract_relation_response(False)
        self.assertEqual(remove_suppression, {
            'id': 1,
            'buyer_contract': 1,
            'partner_contract': 1,
            'suppressed': False,
            'caps': 5,
            'pricing_tier_group': None
        })

    def contract_relation_response(self, suppressed):
        contract_relation = ContractRelation.objects.get(
            buyer_contract=self.buyer_contract_parent.pk,
            partner_contract=self.partner_contract_parent.pk)

        suppression_response = self.c.patch(
            '/api/partner-suppressions/{}/'.format(contract_relation.pk),
            content_type='application/json',
            headers={'Authorization': 'Token {}'.format(self.key)}, data={
                # Can use either 'id' OR buyer_contract.pk AND partner_contract.pk to
                # change suppression
                'buyer_contract': self.buyer_contract_parent.pk,
                'partner_contract': self.partner_contract_parent.pk,
                'suppressed': suppressed
            })

        return suppression_response.json()


class ContractRelationCapsTest(TenantTestCase):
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

        # Create Contract Relation
        self.caps = Caps.objects.create()
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
            suppressed=False,
            caps=self.caps)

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
            parent=self.contract_relation.caps, date=self.month_date.date(),
            limit=5)

        self.day_cap = DayCap.objects.create(parent=self.contract_relation.caps,
                                             date=self.day_date.date(),
                                             limit=5)

        # create user
        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test')

    def test_caps_before_limit(self):
        # month_cap_is_capped
        self.assertEqual(self.contract_relation.month_cap_is_capped(
            self.month_date.date())[0], False)
        # day_cap_is_capped
        self.assertEqual(self.contract_relation.day_cap_is_capped(
            self.day_date.date())[0], False)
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

    def test_caps_after_limit(self):
        self.create_leads()
        # month_cap_is_capped
        self.assertEqual(self.contract_relation.month_cap_is_capped(
            self.month_date.date())[0], True)
        # day_cap_is_capped
        self.assertEqual(self.contract_relation.day_cap_is_capped(
            self.day_date.date())[0], True)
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
        # lead_count_by_month_queryset
        self.assertEqual(
            self.contract_relation.lead_count_by_month_queryset(
                1, self.month_date.date())[0]['leads'], 5)
        # lead_count_by_day_queryset
        self.assertEqual(
            self.contract_relation.lead_count_by_day_queryset(
                1, self.day_date.date())[0]['leads'], 5)
        # sold_leads_count_by_month_queryset
        self.assertEqual(
            self.contract_relation.sold_leads_by_month_queryset(
                1, self.month_date)[0]['leads'], 5)
        # sold_leads_count_by_day_queryset
        self.assertEqual(
            self.contract_relation.sold_leads_by_day_queryset(
                1, self.day_date)[0]['leads'], 5)

    def test_contract_relation_caps_calendar_creation(self):
        """
        Test Creation Of Buyer Contract Caps Calendar to make sure caps, suppressions,
        is_capped,  and leads all return correct values for month and day
        """
        self.create_leads()

        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        day = date(2020, 3, 31)

        caps_calendar_response = self.c.get('/api/caps-calendar/relations/', data={
            'contract_relation': self.contract_relation.pk,
            'date': day.strftime('%Y-%m-%d')
        })

        self.assertEqual(caps_calendar_response.json(), calendar)

        month_date = day.replace(day=1)
        day_date = day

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
        self.assertEqual(self.contract_relation.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(self.contract_relation.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(self.contract_relation.month_cap_leads_sold_count(
            MonthCap.objects.get(date=month_date)), month_leads)
        self.assertEqual(self.contract_relation.day_cap_leads_sold_count(
            DayCap.objects.get(date=day_date)), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(self.contract_relation.caps.monthcap_set.get(
            date__month=month_date.month).limit, month_limit)
        self.assertEqual(self.contract_relation.caps.daycap_set.get(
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


class CustomPricingTierTest(TenantTestCase):
    def setUp(self):
        # Create Client
        self.client = Client.objects.create(name='Powerlifting Gyms',
                                            slug='powerlifting-gym')

        # Create pricing tiers
        self.tier_group = PricingTierGroup.objects.create(name='My Prices')
        PricingTier.objects.create(
            pricing_tier_group=self.tier_group,
            lower_bound=Decimal(0.0),
            upper_bound=Decimal(9.99),
            payout=Decimal(2.5),
            payout_type='Absolute'
        )
        PricingTier.objects.create(
            pricing_tier_group=self.tier_group,
            lower_bound=Decimal(10.0),
            upper_bound=Decimal(19.99),
            payout=Decimal(5.0),
            payout_type='Absolute'
        )

        # Create custom pricing tier
        self.custom_tier = PricingTierGroup.objects.create(name='Custom Tier')
        PricingTier.objects.create(
            pricing_tier_group=self.custom_tier,
            lower_bound=Decimal(100.0),
            upper_bound=Decimal(124.99),
            payout=Decimal(24.99),
            payout_type='Absolute'
        )
        PricingTier.objects.create(
            pricing_tier_group=self.custom_tier,
            lower_bound=Decimal(125.0),
            upper_bound=Decimal(149.99),
            payout=Decimal(50.0),
            payout_type='Absolute'
        )

        # Create PartnerContracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client,
            name='Powerlifters of Utah',
            pricing_tier_group=self.tier_group)

        # Create BuyerContract
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Capped Utah Gyms')

        # Create Contract Relation
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract)

        # Create user
        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test')
        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)
        self.partner_url = '/api/partners/{}/'.format(
            self.partner_contract.pk)
        self.contract_relation_url = '/api/contract-relations/{}/'.format(
            self.contract_relation.pk)

    def test_custom_pricing_tier(self):
        # Check that partner pricing tier gets hit before custom is created
        partner_tier_response = self.c.get(self.partner_url)
        self.assertEqual(
            partner_tier_response.json().get('pricing_tier_group'), self.tier_group.pk)

        # Update contract relation with custom tier
        update_response = self.update_contract_relation()

        self.assertEqual(update_response.get('pricing_tier_group'), self.custom_tier.pk)

    def update_contract_relation(self):
        update_data = {
            'buyer_contract': self.buyer_contract.pk,
            'partner_contract': self.partner_contract.pk,
            'pricing_tier_group': self.custom_tier.pk
        }
        update_response = self.c.put(self.contract_relation_url,
                                     content_type='application/json',
                                     data=update_data)

        return update_response.json()
