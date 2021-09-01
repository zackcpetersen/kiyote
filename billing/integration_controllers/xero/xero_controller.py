import datetime
import pytz
import requests

from rest_framework.response import Response
from xero_python.accounting import AccountingApi, Invoice, Invoices, LineItem
from xero_python.api_client import ApiClient
from xero_python.api_client.configuration import Configuration
from xero_python.api_client.oauth2 import OAuth2Token

from billing.integration_controllers.base_controller import BaseBillingIntegrationController
from billing.integration_controllers.xero import constants as xero_constants
from billing.integration_controllers.xero import serializers as xero_serializers
from neutron.utils import base64_encode


class XeroIntegrationController(BaseBillingIntegrationController):
    base_url = xero_constants.XERO_BASE_URL

    def __init__(self, *args, **kwargs):
        super(XeroIntegrationController, self).__init__(*args, **kwargs)
        self.needs_initial_auth = False
        self.api_client = None
        self.tenant_id = None
        self.authenticate()

    def authenticate(self):
        # https://developer.xero.com/documentation/guides/oauth2/auth-flow

        if self.integration.access_token:
            # adding 30 second buffer to make sure requests will succeed
            now = datetime.datetime.now(tz=pytz.UTC) - datetime.timedelta(seconds=30)
            if self.integration.access_token_expires < now:
                self.refresh_access_token()
        else:
            # User has not authorized us to access Xero at all, needs to go through frontend auth process
            self.needs_initial_auth = True

    def set_xero_api_client(self):
        self.api_client = ApiClient(
            Configuration(
                debug=self.debug,
                oauth2_token=OAuth2Token(
                    client_id=self.integration.client_id,
                    client_secret=self.integration.client_secret)
            ), pool_threads=1)
        self.api_client.set_oauth2_token(self.integration.access_token)
        self.tenant_id = self.get_tenant_id()

    def get_tenant_id(self):
        headers = {'Authorization': 'Bearer {}'.format(self.integration.access_token),
                   'Content-Type': 'application/json'}
        response = requests.get(xero_constants.XERO_CONNECTIONS_ENDPOINT, headers=headers)
        parsed_response = self.parse_response(response, self.integration, 'XeroIntegrationController.get_tenant_id')
        tenant = {}
        for returned_tenant in parsed_response:
            if returned_tenant.get('tenantType') == 'ORGANISATION':
                tenant = returned_tenant

        return tenant.get('tenantId')

    def refresh_access_token(self):
        headers = self.create_headers(self.integration.client_id, self.integration.client_secret)

        data = {'grant_type': 'refresh_token', 'refresh_token': self.integration.refresh_token}
        response = requests.post(xero_constants.XERO_REQUEST_AUTHORIZATION_URL, headers=headers, data=data)
        parsed_response = self.parse_response(response, self.integration,
                                              'XeroIntegrationController.refresh_access_token')

        expires_in = XeroIntegrationController.get_token_expiration(parsed_response.get('expires_in'))
        self.integration.access_token_expires = expires_in
        self.integration.access_token = parsed_response.get('access_token')
        self.integration.save()

    @staticmethod
    def get_token_expiration(expires_in_seconds):
        return datetime.datetime.now(tz=pytz.UTC) + datetime.timedelta(seconds=expires_in_seconds)

    @staticmethod
    def create_headers(client_id, client_secret):
        b64_encoded = base64_encode('{}:{}'.format(client_id, client_secret)).decode('utf-8')
        return {'Authorization': 'Basic {}'.format(b64_encoded)}

    def initial_authorization(self):
        data = {'authorize': self.integration.login_url,
                'message': 'Please use this link to authorize Proton to '
                           'use your Xero Account and try this action again'}
        serializer = xero_serializers.XeroLoginUrlSerializer(data)

        return Response(status=200, data=serializer.data)

    def get_xero_headers(self):
        return {'Authorization': 'Bearer {}'.format(self.integration.access_token),
                   'Content-Type': 'application/json'}

    def generate_invoices(self):
        accouning_api = AccountingApi(self.api_client)
        xero_tenant_id = self.tenant_id
        summarize_errors = 'True'
        accouning_api.create_invoices()

        # TODO this should also send invoices to Xero and set is_draft=False
