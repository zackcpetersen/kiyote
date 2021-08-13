import datetime
import pytz
import requests

from rest_framework.response import Response

from billing.controllers.base_controller import BaseBillingIntegrationController
from billing.controllers.xero import constants as xero_constants
from billing.controllers.xero import serializers as xero_serializers
from neutron.utils import base64_encode


class XeroIntegrationController(BaseBillingIntegrationController):
    base_url = xero_constants.XERO_BASE_URL

    def __init__(self, *args, **kwargs):
        super(XeroIntegrationController, self).__init__(*args, **kwargs)
        self.integration = self.form_data.get('integration')
        self.xero_invoices = {}
        self.proton_invoices = {}
        self.needs_initial_auth = False

        self.authenticate()

    def authenticate(self):
        # https://developer.xero.com/documentation/guides/oauth2/auth-flow

        if self.integration.access_token:
            # adding 30 second buffer to make sure requests will succeed
            now = datetime.datetime.now(tz=pytz.UTC) + datetime.timedelta(seconds=30)
            if self.integration.access_token_expires < now:
                client_id = self.integration.client_id
                client_secret = self.integration.client_secret
                headers = self.create_headers(client_id, client_secret)
                self.refresh_access_token(self.integration, self.base_url, headers)
        else:
            # User has not authorized us to access Xero at all, needs to go through auth process
            self.needs_initial_auth = True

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

    @staticmethod
    def refresh_access_token(integration, url, headers):
        data = {'grant_type': 'refresh_token', 'refresh_token': integration.refresh_token}
        response = requests.post(url, headers=headers, data=data)
        parsed_response = response.json()
        expires_in = XeroIntegrationController.get_token_expiration(parsed_response.get('expires_in'))

        integration.access_token = parsed_response.get('access_token')
        integration.access_token_expires = expires_in
        integration.save()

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
        invoices = self.invoices
        tenant_id = self.get_tenant_id()

        # TODO this should also send invoices to Xero and set is_draft=False
