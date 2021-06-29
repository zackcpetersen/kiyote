from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from clients.models import Client
from contracts import constants as contract_constants
from contracts.models import Vertical
from integrations.controllers.leadhoop import constants as leadhoop_constants
from integrations import models as integration_models
from partners.models import Channel, PartnerContract


class ApiIntegrationTests(TenantTestCase):
    def setUp(self):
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
        self.partner_contract_2 = PartnerContract.objects.create(
            client=self.api_client,
            name='Api Contract',
            status=contract_constants.STATUS_ACTIVE,
            channel=self.api_channel)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        self.update_integration_contract_order_url = '/api/update-order/api-integration-contracts/'
        self.update_integration_contract_status_url = '/api/update-status/api-integration-contracts/'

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
