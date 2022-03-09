import datetime
import pytz

from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from caps.models import DayCap, MonthCap, Caps
from clients.models import Client
from contracts import constants as contract_constants
from contracts.models import Vertical
from forms import constants as form_constants
from forms.models import BaseTextField, TextField
from integrations.controllers.leadcurrent import example_search_response as leadcurrent_example
from integrations.controllers.leadhoop import constants as leadhoop_constants
from integrations.controllers.leadhoop import example_search_response as leadhoop_example
from integrations import models as integration_models
from leads.models import Lead
from partners.models import Campaign, Channel, PartnerContract
from search.models import ParentSearch


class ApiIntegrationTests(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.api_client = Client.objects.create(name='LeadHoop', slug='leadhoop-api')
        self.api_channel = Channel.objects.create(name='API Contracts')
        self.education_vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.integration_contract_provide = integration_models.ApiIntegrationContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.api_client,
            name='Provide Media',
            order=2,
            vertical=self.education_vertical)
        self.integration_contract_provide.channels.add(self.api_channel)
        self.integration_contract_astoria = integration_models.ApiIntegrationContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.api_client,
            name='AstoriaWeb',
            order=1,
            vertical=self.education_vertical)
        self.integration_contract_astoria.channels.add(self.api_channel)
        self.integration_contract_degreescout = integration_models.ApiIntegrationContract.objects.create(
            status=contract_constants.STATUS_ACTIVE,
            client=self.api_client,
            name='DegreeScoutWeb',
            order=2,
            vertical=self.education_vertical)
        self.integration_contract_degreescout.channels.add(self.api_channel)
        self.api_integration_provide = integration_models.LeadHoopApiIntegration.objects.create(
            name='ProvideMediaWeb',
            contract=self.integration_contract_provide,
            search_url='http://providemedia-api.leadhoop.com/v1/searches',
            submit_url='http://providemedia-api.leadhoop.com/v1/lead_requests',
            api_partner_code='s0O5wBs6hmiRyf7cqp1Eqw',
            api_username='RyanK1',
            api_password='WebNeu#@!',
            version=leadhoop_constants.LEADHOOP_API_V1)
        self.api_integration_astoria = integration_models.LeadHoopApiIntegration.objects.create(
            name='AstoriaWeb',
            contract=self.integration_contract_astoria,
            search_url='http://astoria-api.leadhoop.com/v1/searches',
            submit_url='http://astoria-api.leadhoop.com/v1/lead_requests',
            api_partner_code='Kvq1piITHvLRokf7VaJbYw',
            api_username='Ninteractive',
            api_password='E6B139dfyXye')
        self.api_integration_degreescout = integration_models.LeadCurrentApiIntegration.objects.create(
            name='DegreeScoutWeb',
            contract=self.integration_contract_degreescout,
            search_url='https://leadcurrentcrm.com/onesearch/xapiv3/search/',
            submit_url='https://leadcurrentcrm.com/onesearch/xapiv3/submit/',
            access_key='6e296fe9-635f-48d0-a480-42eae54984d3')
        self.partner_contract = PartnerContract.objects.create(
            client=self.api_client,
            name='Api Contract',
            status=contract_constants.STATUS_ACTIVE,
            channel=self.api_channel,
            vertical=self.education_vertical)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='Operation Quarantine Get-Swole',
            code='get-swole')

        self.month_date = datetime.datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=pytz.UTC)
        self.day_date = datetime.datetime(2020, 3, 31, 20, 26, 0, 0, tzinfo=pytz.UTC)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        self.update_integration_contract_order_url = '/api/update-order/api-integration-contracts/'
        self.update_integration_contract_status_url = '/api/update-status/api-integration-contracts/'
        self.integration_caps_calendar_url = '/api/caps-calendar/integrations/{}/'

    def test_contract_relation_caps(self):
        """
        Test Caps stays same after save
        """
        # Check for Caps on Partner Contract
        self.assertIsInstance(self.integration_contract_astoria.caps, Caps)

        # Save and check caps again
        caps_pk = self.integration_contract_astoria.caps.pk
        self.integration_contract_astoria.order = 5
        self.integration_contract_astoria.save()

        self.assertEqual(caps_pk, self.integration_contract_astoria.caps.pk)

    def test_bulk_update_integration_contract_order(self):
        provide_order = 1
        astoria_order = 0
        data = [{'contract': self.integration_contract_provide.pk, 'order': provide_order},
                {'contract': self.integration_contract_astoria.pk, 'order': astoria_order}]

        self.c.post(self.update_integration_contract_order_url, data=data, content_type='application/json')
        self.integration_contract_provide.refresh_from_db()
        self.integration_contract_astoria.refresh_from_db()
        self.assertEqual(self.integration_contract_provide.order, provide_order)
        self.assertEqual(self.integration_contract_astoria.order, astoria_order)

    def test_bulk_update_integration_contract_status(self):
        self.assertEqual(self.integration_contract_astoria.status, contract_constants.STATUS_ACTIVE)
        self.assertEqual(self.integration_contract_provide.status, contract_constants.STATUS_ACTIVE)

        data = {'status': contract_constants.STATUS_PAUSED,
                'contracts': [self.integration_contract_astoria.pk, self.integration_contract_provide.pk]}

        self.c.post(self.update_integration_contract_status_url, data, content_type='application/json')

        self.integration_contract_provide.refresh_from_db()
        self.integration_contract_astoria.refresh_from_db()
        self.assertEqual(self.integration_contract_astoria.status, contract_constants.STATUS_PAUSED)
        self.assertEqual(self.integration_contract_provide.status, contract_constants.STATUS_PAUSED)

    def test_integration_caps_calendar_creation(self):
        month_cap = MonthCap.objects.create(
            parent=self.integration_contract_astoria.caps,
            date=self.month_date.date(),
            limit=5
        )
        day_cap = DayCap.objects.create(
            parent=self.integration_contract_astoria.caps,
            date=self.day_date.date(),
            limit=5
        )
        self.create_leads(self.day_date)

        caps_calendar_response = self.c.get(self.integration_caps_calendar_url.format(
            self.integration_contract_astoria.pk), data={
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
        self.assertEqual(self.integration_contract_astoria.month_cap_is_capped(month_date)[0],
                         month_is_capped)
        self.assertEqual(self.integration_contract_astoria.day_cap_is_capped(day_date)[0],
                         day_is_capped)

        # test month_cap_leads_count & day_cap_leads_count vs caps calendar
        self.assertEqual(self.integration_contract_astoria.month_cap_leads_sold_count(
            month_cap), month_leads)
        self.assertEqual(self.integration_contract_astoria.day_cap_leads_sold_count(
            day_cap), day_leads)

        # test month_cap limit & day_cap limit vs caps calendar
        self.assertEqual(self.integration_contract_astoria.caps.monthcap_set.get(
            date=month_date).limit, month_limit)
        self.assertEqual(self.integration_contract_astoria.caps.daycap_set.get(
            date=day_date).limit, day_limit)

    def create_leads(self, date):
        for i in range(1, 5):
            Lead.objects.create(
                campaign=self.campaign,
                api_contract=self.integration_contract_astoria,
                data={'email': 'test_lead_secondary_{}@gmail.com'.format(i)})
            Lead.objects.create(
                campaign=self.campaign,
                api_contract=self.integration_contract_provide,
                data={'email': 'test_lead_{}@gmail.com'.format(i)}
            )

        for lead in Lead.objects.filter(api_contract=self.integration_contract_astoria):
            lead.created_at = date
            lead.sold_at = date
            lead.save()

    def test_leadhoop_standardization(self):
        parent_search = ParentSearch.objects.create(vertical=self.education_vertical, campaign=self.campaign)
        leadhoop_search = integration_models.LeadHoopIntegrationSearch.objects.create(
            integration=self.api_integration_astoria, parent=parent_search,
            parsed_response=leadhoop_example.astoria_search_response, status_code=200,
            raw_response=str(leadhoop_example.astoria_search_response),
            has_results=True, successful=True)

        self.external_actual_vs_expected(leadhoop_search, leadhoop_example.standardized_response)

    def test_leadcurrent_standardization(self):
        parent_search = ParentSearch.objects.create(vertical=self.education_vertical, campaign=self.campaign)
        data = {
            # This data is obtained in from the search api and used in the results api for lead current
            'search_response': {
                'accesskey': '6e296fe9-635f-48d0-a480-42eae54984d3',
                'search_identifier': '98598d7f-854f-4cf8-9980-d351812fa769'
            }
        }
        leadcurrent_search = integration_models.LeadCurrentIntegrationSearch.objects.create(
            integration=self.api_integration_degreescout, parent=parent_search,
            parsed_response=leadcurrent_example.degreescout_search_response, status_code=200,
            raw_response=str(leadcurrent_example.degreescout_search_response),
            has_results=True, successful=True, data=data)

        self.external_actual_vs_expected(leadcurrent_search, leadcurrent_example.standardized_response)

    def external_actual_vs_expected(self, actual_search, saved_search):
        actual_search.standardize_response()

        actual_response = actual_search.standardized_response['offers']
        expected_response = saved_search['offers']

        self.assertEqual(len(actual_response), len(expected_response))
        self.assertEqual(len(actual_response[0]['custom_questions']),
                         len(expected_response[0]['custom_questions']))
        self.assertEqual(len(actual_response[0]['product_groups'][0]['products']),
                         len(expected_response[0]['product_groups'][0]['products']))

    def test_integration_custom_form_validation(self):
        contract = self.integration_contract_astoria
        base_text_field = BaseTextField.objects.create(
            type=form_constants.FIELD_TYPE_TEXT,
            label='Optin Leadid',
            name='optin_leadid',
            required=True)

        text_field = TextField.clone_base_field(contract.form, 0, base_text_field)
        text_field.mapping = 'lead[service_leadid]'
        text_field.required = True
        text_field.save()

        form_valid, exceptions = contract.integration_custom_form_is_valid({})
        self.assertFalse(form_valid)

        data = {'lead[service_leadid]': 'testing'}
        form_valid, exceptions = contract.integration_custom_form_is_valid(data)

        self.assertTrue(form_valid)
