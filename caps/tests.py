import calendar
import random
from datetime import date, datetime, timedelta

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import Offer, BuyerContract
from caps.api import constants as caps_constants
from caps.models import MonthCap, DayCap
from clients.models import Client
from contracts.models import ContractRelation
from leads.models import Lead
from partners.models import Campaign, PartnerContract
from products.models import Product


class CapsCalendarCreationTest(TenantTestCase):
    def setUp(self):
        # Create Client
        self.client = Client.objects.create(name='Powerlifting Gyms',
                                            slug='powerlifting-gym')

        # Create PartnerContracts
        self.partner_contract_suppressed = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah')
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Powerlifters of Utah')
        # partner_contract_capped

        # Create BuyerContracts
        self.buyer_contract_suppressed = BuyerContract.objects.create(
            client=self.client, name='Suppressed Utah Gyms')
        self.buyer_contract = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        self.buyer_contract_capped = BuyerContract.objects.create(
            client=self.client, name='Capped Utah Gyms')

        # Create Campaign object
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='Operation Quarantine Get-Swole', code='get-swole')
        self.campaign_suppressed = Campaign.objects.create(
            contract=self.partner_contract_suppressed,
            name='Suppressed - Operation Lose All My Gains',
            code='gains-gone')

        # Create Suppression
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract_suppressed,
            partner_contract=self.partner_contract_suppressed,
            suppressed=True)

        # Create Product
        self.product = Product.objects.create(name='Quarantine Muscle Egg')

        # Create Offer objects
        self.offer = Offer.objects.create(
            name='Swole Delivery To Your Door',
            contract=self.buyer_contract,
            product=self.product)

        self.offer_capped = Offer.objects.create(
            name='Capped Swole Delivery To Your Door',
            contract=self.buyer_contract_capped,
            product=self.product)

        self.offer_suppressed = Offer.objects.create(
            name='Suppressed Swole Delivery To Your Door',
            contract=self.buyer_contract_suppressed,
            product=self.product)

        # create caps
        year = 2020
        month = 3

        self.mar_monthcap = MonthCap.objects.create(
            parent=self.buyer_contract_capped.caps, date=date(year, month, 1),
            limit=9)
        self.apr_monthcap = MonthCap.objects.create(
            parent=self.buyer_contract_capped.caps, date=date(year, month + 1, 1),
            limit=10)
        for day in range(1, calendar.monthrange(year, month)[1] + 1):
            if day % 1 == 0:  # only odd days
                DayCap.objects.create(parent=self.buyer_contract_capped.caps, date=date(year, month, day), limit=3)

        # Function that returns list of ranges (for datetime objects in this case)
        def perdelta(start, end, delta):
            times = []
            curr = start
            while curr < end:
                times.append(curr)
                curr += delta
            return times

        last_day = calendar.monthrange(year, month)[1]
        # list between last 5 seconds of march and first 5 seconds of april
        self.mar_time_range = perdelta(datetime(year, month, last_day, 23, 59, 55, 000000, tzinfo=pytz.UTC), datetime(
            year, month + 1, 1, 0, 0, 0, 000000, tzinfo=pytz.UTC), timedelta(seconds=1))
        self.apr_time_range = perdelta(datetime(year, month + 1, 1, 0, 0, 0, 000000, tzinfo=pytz.UTC), datetime(
            year, month + 1, 1, 0, 0, 5, 999999, tzinfo=pytz.UTC), timedelta(seconds=1))

        # Create leads
        for i in range(1, 10):
            # regular
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer,
                data={'email': 'lead_{}'.format(i)})
            # capped
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_capped,
                data={'email': 'capped_lead_{}@gmail.com'.format(i)})
            # not suppressed
            Lead.objects.create(
                campaign=self.campaign,
                offer=self.offer_suppressed,
                data={'email': 'suppressed_lead_{}'.format(i)})
            Lead.objects.create(
                campaign=self.campaign_suppressed,
                offer=self.offer,
                data={'email': 'suppressed_lead_{}'.format(i)})
            # suppressed
            Lead.objects.create(
                campaign=self.campaign_suppressed,
                offer=self.offer_suppressed,
                data={'email': 'suppressed_capped_lead_{}'.format(i)})
            # suppressed and capped
            Lead.objects.create(
                campaign=self.campaign_suppressed,
                offer=self.offer_capped,
                data={'email': 'suppressed_capped_lead_{}'.format(i)})

        # change lead.created_at to be useful
        upper = len(range(1, 10)) * 6  # this should equal the amount of leads created above
        for i in range(1, upper + 1):
            if i <= upper / 2:
                created_at = random.choice(self.mar_time_range)
                lead = Lead.objects.get(pk=i)
                lead.created_at = created_at
                lead.save()
            elif i > upper / 2:
                created_at = random.choice(self.apr_time_range)
                lead = Lead.objects.get(pk=i)
                lead.created_at = created_at
                lead.save()

        # create user
        self.user = User.objects.create_user(email='caps-test@gmail.com',
                                             first_name='zack', last_name='test',
                                             password='test')

    def test_caps_calendar_creation(self):
        """
        Test Creation Of Caps Calendar to make sure caps, suppressions, is_capped,
        and leads all return correct values for month and day
        """

        capped_bc = BuyerContract.objects.get(pk=3)
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        day = date(2020, 3, 31)

        caps_calendar_response = self.c.get('/api/caps-calendar/', data={
            'buyer_contract': capped_bc.pk,
            'date': day.strftime('%Y-%m-%d')
        })

        self.assertEqual(caps_calendar_response.json(), caps_constants.calendar)

        month_date = day.replace(day=1)
        day_date = day

        for month in caps_constants.calendar['month_caps']:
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
        self.assertEqual(capped_bc.month_cap_is_capped(month_date)[0], month_is_capped)
        self.assertEqual(capped_bc.day_cap_is_capped(day_date)[0], day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(capped_bc.month_cap_leads_count(
            MonthCap.objects.get(date=month_date)), month_leads)
        self.assertEqual(capped_bc.day_cap_leads_count(
            DayCap.objects.get(date=day_date)), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(capped_bc.caps.monthcap_set.get(
            date__month=month_date.month).limit, month_limit)
        self.assertEqual(capped_bc.caps.daycap_set.get(
            date=day_date).limit, day_limit)
