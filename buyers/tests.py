from datetime import datetime
from decimal import Decimal

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.constants import calendar
from buyers.exceptions import BuyerChannelNotAllowedException, BuyerContractDuplicateFieldException
from buyers.models import BuyerContract, Offer, BuyerGroup
from caps.models import MonthCap, DayCap, Caps
from clients.models import Client as ClientModel
from contracts import constants as contract_constants
from contracts.models import ContractRelation
from deliveries.models import BuyerDelivery
from forms import constants as form_constants
from forms.models import BaseTextField, BaseOptionField, TextField, OptionField
from leads.models import Lead
from partners.models import Campaign, Channel, PartnerContract, PricingTier, \
    PricingTierGroup
from products.models.core_models import Brand, Product, ProductGroup


class BuyerContractTests(TenantTestCase):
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
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client,
            name='Online Fitness',
            buyer_group=self.buyer_group,
            rpl=Decimal(10.0)
        )
        self.buyer_contract_secondary = BuyerContract.objects.create(
            client=self.client,
            name='Home Workouts',
            buyer_group=self.buyer_group
        )

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client,
            name='PC Main',
            pricing_tier_group=self.tier_group
        )
        self.partner_contract_secondary = PartnerContract.objects.create(
            client=self.client,
            name='PC Secondary'
        )

        # Create Contract Relations
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
            caps=Caps.objects.create()
        )

        # Create Buyer Deliveries
        self.delivery_main = BuyerDelivery.objects.create(
            type='MockHttpPostDelivery',
            response_parser='MockResponseParser',
            target='https://www.literally-doesnt-matter.com/',
            buyer_contract=self.buyer_contract
        )
        self.delivery_secondary = BuyerDelivery.objects.create(
            type='MockHttpPostDelivery',
            response_parser='MockResponseParser',
            target='https://www.literally-doesnt-matter.com/',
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
        self.offer_secondary = Offer.objects.create(
            name='Secondary Offer',
            contract=self.buyer_contract_secondary,
            product=self.product
        )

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
                                             password='test')

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        # Misc
        self.buyer_url = '/api/buyers/'
        self.partner_url = '/api/partners/'
        self.contract_relation_url = '/api/contract-relations/'
        self.channel_url = '/api/channels/'
        self.caps_calendar_url = '/api/caps-calendar/'
        self.group_api_url = '/api/pricing-tier-groups/'
        self.tier_api_url = '/api/pricing-tiers/'
        self.update_buyer_contract_status_url = '/api/update-status/buyers/'
        self.archived_contracts_url = '/api/archived-contracts/buyers/'
        self.create_text_fields_url = '/api/create-text-fields/buyers/'
        self.create_option_fields_url = '/api/create-option-fields/buyers/'
        self.delete_fields_url = '/api/delete-fields/buyers/'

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
        Test BuyerContractSuppressionMixin.is_suppressed
        """
        self.assertFalse(self.buyer_contract.is_suppressed(self.partner_contract)[0])
        cr_url = '{}{}/'.format(self.contract_relation_url, self.contract_relation.pk)
        response = self.c.get(cr_url, content_type='application/json')
        update_data = response.json()
        update_data.update({'suppressed': True})
        self.c.put(cr_url, content_type='application/json', data=update_data)

        self.assertTrue(self.buyer_contract.is_suppressed(
            self.partner_contract))

    def test_caps_before_limit(self):
        bc_url = '{}{}/'.format(self.buyer_url, self.buyer_contract.pk)
        response = self.c.get(bc_url)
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

        # is_capped for buyer contract
        self.assertTrue(self.buyer_contract.is_capped(date=self.day_date)[0])

        # Test api endpoint
        bc_url = '{}{}/'.format(self.buyer_url, self.buyer_contract.pk)
        response = self.c.get(bc_url)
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

        # Test that caps calendar returns expected result -- saved in constant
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
        self.assertEqual(self.buyer_contract.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(self.buyer_contract.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(self.buyer_contract.month_cap_leads_sold_count(
            MonthCap.objects.get(date=month_date)), month_leads)
        self.assertEqual(self.buyer_contract.day_cap_leads_sold_count(
            DayCap.objects.get(date=day_date)), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(self.buyer_contract.caps.monthcap_set.get(
            date=month_date).limit, month_limit)
        self.assertEqual(self.buyer_contract.caps.daycap_set.get(
            date=day_date).limit, day_limit)

    def test_partner_channel_api(self):
        # Create Channels
        channel = Channel.objects.create(name="My Channel")

        bc_url = '{}{}/'.format(self.buyer_url, self.buyer_contract_secondary.pk)
        buyer_response_before_update = self.c.get(bc_url)

        # Test that no channels exist yet
        self.assertEqual(buyer_response_before_update.json().get('channels'), [])

        # Add channels via api
        self.c.patch(
            bc_url,
            content_type='application/json',
            data={'channels': [channel.pk]}
        )
        buyer_response_after_update = self.c.get(bc_url)

        # Test that channels exist
        self.assertEqual(buyer_response_after_update.json().get('channels'), [channel.pk])

    def test_check_channels(self):
        channel = Channel.objects.create(name='My Other Channel')
        self.buyer_contract.channels.add(channel)
        self.partner_contract.channel = channel
        self.partner_contract.save()

        # Testing Check channels from is_vendable
        bc_channel_pc_channel = self.buyer_contract.check_channels(
            self.partner_contract)[0]

        bc_channel_pc_no_channel = self.buyer_contract.check_channels(
            self.partner_contract_secondary)[0]

        bc_no_channel_pc_channel = self.buyer_contract_secondary.check_channels(
            self.partner_contract)[0]

        bc_no_channel_pc_no_channel = self.buyer_contract_secondary.check_channels(
            self.partner_contract_secondary)[0]

        self.assertTrue(bc_channel_pc_channel)
        self.assertFalse(bc_channel_pc_no_channel)
        self.assertFalse(bc_no_channel_pc_channel)
        self.assertFalse(bc_no_channel_pc_no_channel)

        # check receiver in buyers/mixins to make sure we can't create dupe channel in contract family
        self.buyer_contract_child = BuyerContract.objects.create(
            client=self.client,
            name='Online Fitness',
            buyer_group=self.buyer_group,
            rpl=Decimal(10.0),
            parent=self.buyer_contract
        )
        with self.assertRaises(BuyerChannelNotAllowedException):
            self.buyer_contract_child.channel = channel
            self.buyer_contract_child.save()

    def test_buyer_contract_form(self):
        base_field = BaseTextField.objects.create(
            name='phone1', label='Phone 1', type='text')
        # create duplicate text field
        text_field = TextField.objects.create(
            form=self.buyer_contract.form, label='Phone', mapping='phone1', order=0, base_field=base_field)
        self.buyer_contract.name = 'updated name'
        self.buyer_contract.save()

        # assert duplicate field exception gets raised
        with self.assertRaises(BuyerContractDuplicateFieldException):
            TextField.objects.create(
                form=self.buyer_contract.form, label='Phone', mapping='phone1', order=0, base_field=base_field)

        # Create lead with phone number for search form is valid check
        lead = Lead.objects.create(campaign=self.campaign, offer=self.offer, data={'phone1': '4804206969'})
        valid, exceptions = self.buyer_contract.search_form_is_valid(lead.data)
        self.assertTrue(valid)

        # test scrub form is valid
        valid, exceptions = self.buyer_contract.scrub_form_is_valid(lead.data)
        self.assertTrue(valid)

        # raise Buyer Contract form exception
        base_field.name = 'yo_mamma'
        base_field.save()

        valid, exceptions = self.buyer_contract.scrub_form_is_valid(lead.data)
        self.assertFalse(valid)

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
        bc_status_response = self.c.post(self.update_buyer_contract_status_url, data=status_data)

        archived_contracts = self.c.get(self.archived_contracts_url)
        self.assertEqual(bc_status_response.json(), archived_contracts.json())

    def test_buyer_contract_form_field_add_delete(self):
        # Assert no form fields exist
        bc_response = self.c.get('{}{}/'.format(self.buyer_url, self.buyer_contract.pk))
        self.assertFalse(bc_response.json()['form']['fields'])

        # Create base form fields
        self.base_text_first_name = BaseTextField.objects.create(
            type=form_constants.FIELD_TYPE_TEXT,
            name='First Name',
            label='first_name',
        )
        self.base_text_phone = BaseTextField.objects.create(
            type=form_constants.FIELD_TYPE_TEXT,
            name='Phone Number',
            label='phone',
        )
        self.base_option_state = BaseOptionField.objects.create(
            type=form_constants.FIELD_TYPE_SELECT,
            name='State',
            label='state',
        )
        self.base_option_gender = BaseOptionField.objects.create(
            type=form_constants.FIELD_TYPE_SELECT,
            name='Gender',
            label='gender',
        )

        # Create form fields
        label = 'First_name'
        order = 1
        text_field_data = {
            'contracts': [self.buyer_contract.pk, self.buyer_contract_secondary.pk],
            'base_field': self.base_text_first_name.pk,
            'type': form_constants.FIELD_TYPE_TEXT,
            'label': label,
            'mapping': label.lower(),
            'order': order,
            'deliver': True
        }
        self.create_form_fields(self.create_text_fields_url, label, text_field_data)

        label = 'Phone'
        order += 1
        text_field_data = {
            'contracts': [self.buyer_contract.pk, self.buyer_contract_secondary.pk],
            'base_field': self.base_text_phone.pk,
            'type': form_constants.FIELD_TYPE_TEXT,
            'label': label,
            'mapping': label.lower(),
            'order': order,
            'deliver': True
        }
        self.create_form_fields(self.create_text_fields_url, label, text_field_data)

        label = 'State'
        order += 1
        option_field_data = {
            'contracts': [self.buyer_contract.pk, self.buyer_contract_secondary.pk],
            'base_field': self.base_option_state.pk,
            'type': form_constants.FIELD_TYPE_SELECT,
            'label': label,
            'mapping': label.lower(),
            'order': order,
            'deliver': False
        }
        self.create_form_fields(self.create_option_fields_url, label, option_field_data)

        label = 'Gender'
        order += 1
        option_field_data = {
            'contracts': [self.buyer_contract.pk, self.buyer_contract_secondary.pk],
            'base_field': self.base_option_gender.pk,
            'type': form_constants.FIELD_TYPE_SELECT,
            'label': label,
            'mapping': 'gender',
            'order': order,
            'deliver': False
        }
        self.create_form_fields(self.create_option_fields_url, label, option_field_data)

        # Delete form fields
        delete_data = {
            'contract': self.buyer_contract.pk,
            'fields': [field.pk for field in self.buyer_contract.form.fields.all()]
        }
        delete_response = self.c.post(self.delete_fields_url, data=delete_data)
        self.assertFalse(delete_response.json()['form']['fields'])

        delete_data = {
            'contract': self.buyer_contract_secondary.pk,
            'fields': [field.pk for field in self.buyer_contract_secondary.form.fields.all()]
        }
        delete_response = self.c.post(self.delete_fields_url, data=delete_data)
        self.assertFalse(delete_response.json()['form']['fields'])

    def create_form_fields(self, url, label, data):
        response = self.c.post(url, data=data)
        for contract in response.json():
            self.assertEqual(contract['form']['fields'][-1]['label'], label)

    def create_leads(self, date):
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
            lead.created_at = date
            lead.sold_at = date
            lead.save()
