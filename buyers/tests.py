from datetime import datetime, timedelta

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.constants import calendar
from buyers.models import BuyerContract, Offer, BuyerGroup
from caps.models import MonthCap, DayCap
from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from leads.models import Lead
from partners.models import Campaign, Channel, PartnerContract
from products.models.core_models import Brand, Product, ProductGroup


class BuyerGroupDuplicateLeadsTest(TenantTestCase):
    def setUp(self):
        # Create Clients
        self.client_utah = ClientModel.objects.create(
            name='Powerlifting Gyms Utah', slug='powerlifting-gym-utah')
        self.client_cali = ClientModel.objects.create(
            name='Powerlifting Gyms Cali', slug='powerlifting-gym-cali')
        self.partner_client = ClientModel.objects.create(
            name='All The Meatheads', slug='meatheads')

        # Create Buyer Group
        self.buyer_group = BuyerGroup.objects.create(name='National Gyms')

        # Create BuyerContracts
        self.buyer_contract_utah = BuyerContract.objects.create(
            client=self.client_utah, name='Utah Gyms',
            buyer_group=self.buyer_group)
        self.buyer_contract_cali = BuyerContract.objects.create(
            client=self.client_cali, name='California Gyms',
            buyer_group=self.buyer_group)

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.partner_client, name='Meatheads United')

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
        self.offer_utah = Offer.objects.create(
            name='Swole Delivery To Your Utah Door',
            contract=self.buyer_contract_utah,
            product=self.product)
        self.offer_cali = Offer.objects.create(
            name='Swole Delivery To Your Cali Door',
            contract=self.buyer_contract_cali,
            product=self.product)

    def test_check_leads_in_buyer_group(self):
        """
        Test check_leads_in_buyer_group - checks all other leads within buyer contracts in
        the same buyer group and returns True if duplicate is found
        """
        # Test before any leads are created
        email = 'test_lead_cali1@gmail.com'
        self.assertEqual(
            False, self.buyer_contract_utah.check_leads_in_buyer_group(email)[0])

        self.create_leads()

        # Test after leads are created and duplicate email is searched
        self.assertEqual(
            True, self.buyer_contract_utah.check_leads_in_buyer_group(email)[0])

    def create_leads(self):
        for i in range(1, 3):
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_utah,
                data={'email': 'test_lead_utah{}@gmail.com'.format(i)})
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_cali,
                data={'email': 'test_lead_cali{}@gmail.com'.format(i)})

        for lead in Lead.objects.filter(campaign=self.campaign):
            lead.created_at = datetime.now(tz=pytz.UTC) - timedelta(days=10)
            lead.sold_at = datetime.now(tz=pytz.UTC) - timedelta(days=7)
            lead.save()


class BuyerContractSuppressionTest(TenantTestCase):
    def setUp(self):
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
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
        """
        Test BuyerContractSuppressionMixin.is_suppressed
        """
        self.assertTrue(self.buyer_contract_parent.is_suppressed(
            self.partner_contract_parent))


class BuyerContractCapsTest(TenantTestCase):
    def setUp(self):
        # Create Client
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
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

        # Create Offer object
        self.offer_capped = Offer.objects.create(
            name='Capped Swole Delivery To Your Door',
            contract=self.buyer_contract,
            product=self.product)

        self.month_date = datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=pytz.UTC)
        self.day_date = datetime(2020, 3, 31, 20, 26, 0, 0, tzinfo=pytz.UTC)

        # Create Caps
        self.month_cap = MonthCap.objects.create(
            parent=self.buyer_contract.caps, date=self.month_date.date(),
            limit=5)

        self.day_cap = DayCap.objects.create(parent=self.buyer_contract.caps,
                                             date=self.day_date.date(),
                                             limit=5)

        # create user
        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack',
                                             last_name='test',
                                             password='test')

    def test_caps_before_limit(self):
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

    def test_caps_after_limit(self):
        self.create_leads()
        # month_cap_is_capped
        self.assertEqual(self.buyer_contract.month_cap_is_capped(
            self.month_date.date())[0], True)
        # day_cap_is_capped
        self.assertEqual(self.buyer_contract.day_cap_is_capped(
            self.day_date.date())[0], True)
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
        # lead_count_by_month_queryset
        self.assertEqual(
            self.buyer_contract.lead_count_by_month_queryset(
                1, self.month_date)[0]['leads'], 5)
        # lead_count_by_day_queryset
        self.assertEqual(
            self.buyer_contract.lead_count_by_day_queryset(
                1, self.day_date)[0]['leads'], 5)
        # sold_leads_count_by_month_queryset
        self.assertEqual(
            self.buyer_contract.sold_leads_by_month_queryset(
                1, self.month_date)[0]['leads'], 5)
        # sold_leads_count_by_day_queryset
        self.assertEqual(
            self.buyer_contract.sold_leads_by_day_queryset(
                1, self.day_date)[0]['leads'], 5)

    def test_buyer_caps_calendar_creation(self):
        """
        Test Creation Of Buyer Contract Caps Calendar to make sure caps, suppressions,
        is_capped,  and leads all return correct values for month and day
        """
        self.create_leads()

        capped_bc = self.buyer_contract
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        caps_calendar_response = self.c.get('/api/caps-calendar/buyers/{}/'.format(self.buyer_contract.pk), data={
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
        self.assertEqual(capped_bc.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(capped_bc.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(capped_bc.month_cap_leads_sold_count(
            MonthCap.objects.get(date=month_date)), month_leads)
        self.assertEqual(capped_bc.day_cap_leads_sold_count(
            DayCap.objects.get(date=day_date)), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(capped_bc.caps.monthcap_set.get(
            date=month_date).limit, month_limit)
        self.assertEqual(capped_bc.caps.daycap_set.get(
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


class BuyerChannelRestrictedTest(TenantTestCase):
    def setUp(self):
        # Create Client
        self.client = ClientModel.objects.create(
            name='The Best Client', slug='best-client')

        # Create Channel
        self.channel = Channel.objects.create(name="My Channel")

        # Create Partner Contracts
        self.partner_contract_channel = PartnerContract.objects.create(
            client=self.client, name='PC Channel', channel=self.channel)
        self.partner_contract_no_channel = PartnerContract.objects.create(
            client=self.client, name='PC No Channel')

        # Create Buyer Contracts
        self.buyer_contract_channel = BuyerContract.objects.create(
            client=self.client, name="BC Channel")
        self.buyer_contract_channel.channels.add(self.channel)
        self.buyer_contract_no_channel = BuyerContract.objects.create(
            client=self.client, name="BC No Channel")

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
        self.offer_channel = Offer.objects.create(
            name='Gonna Get Blocked By The Channel',
            contract=self.buyer_contract_channel,
            product=self.product)
        self.offer_no_channel = Offer.objects.create(
            name='NOT Gonna Get Blocked By The Channel',
            contract=self.buyer_contract_no_channel,
            product=self.product)

        # Create Campaign
        self.campaign_channel = Campaign.objects.create(
            contract=self.partner_contract_channel,
            name='Channel Contract',
            code='channel')
        self.campaign_no_channel = Campaign.objects.create(
            contract=self.partner_contract_no_channel,
            name='No Channel Contract',
            code='no-channel')

        # Create Leads
        Lead.objects.create(
            campaign=self.campaign_channel,
            offer=self.offer_channel,
            data={'email': 'test_lead_1@gmail.com'})
        Lead.objects.create(
            campaign=self.campaign_no_channel,
            offer=self.offer_no_channel,
            data={'email': 'test_lead_2@gmail.com'})

    def test_check_channels(self):
        bc_channel_pc_channel = self.buyer_contract_channel.check_channels(
            self.partner_contract_channel)[0]

        bc_channel_pc_no_channel = self.buyer_contract_channel.check_channels(
            self.partner_contract_no_channel)[0]

        bc_no_channel_pc_channel = self.buyer_contract_no_channel.check_channels(
            self.partner_contract_channel)[0]

        bc_no_channel_pc_no_channel = self.buyer_contract_no_channel.check_channels(
            self.partner_contract_no_channel)[0]

        self.assertEqual(bc_channel_pc_channel, True)
        self.assertEqual(bc_channel_pc_no_channel, False)
        self.assertEqual(bc_no_channel_pc_channel, False)
        self.assertEqual(bc_no_channel_pc_no_channel, False)
