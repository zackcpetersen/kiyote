import datetime
import pytz
import requests
import json

from rest_framework.response import Response

from billing.integration_controllers.base_controller import BaseBillingIntegrationController, BillingIntegrationError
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
            if True:
                token_response = self.refresh_access_token()
                if token_response == {'error': 'invalid_grant'}:
                    self.needs_initial_auth = True
        else:
            # User has not authorized us to access Xero at all, needs to go through frontend auth process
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

    def refresh_access_token(self):
        headers = self.create_headers(self.integration.client_id, self.integration.client_secret)

        data = {'grant_type': 'refresh_token', 'refresh_token': self.integration.refresh_token}
        response = requests.post(xero_constants.XERO_REQUEST_AUTHORIZATION_URL, headers=headers, data=data)
        parsed_response = self.parse_response(response, self.integration,
                                              'XeroIntegrationController.refresh_access_token')
        if parsed_response.get('error') == 'invalid_grant':
            return parsed_response
        else:
            expires_in = XeroIntegrationController.get_token_expiration(parsed_response.get('expires_in'))
            self.integration.access_token_expires = expires_in
            self.integration.access_token = parsed_response.get('access_token')
            self.integration.refresh_token = parsed_response.get('refresh_token')
            self.integration.save()

    @staticmethod
    def get_token_expiration(expires_in_seconds):
        return datetime.datetime.now(tz=pytz.UTC) + datetime.timedelta(seconds=expires_in_seconds)

    @staticmethod
    def create_headers(client_id, client_secret):
        b64_encoded = base64_encode('{}:{}'.format(client_id, client_secret)).decode('utf-8')
        return {'Authorization': 'Basic {}'.format(b64_encoded)}

    @staticmethod
    def get_corresponding_item_code(line_item):
        return line_item

    def initial_authorization(self):
        data = {'authorize': self.integration.login_url,
                'message': 'Please use this link to authorize Proton to '
                           'use your Xero Account and try this action again'}
        serializer = xero_serializers.XeroLoginUrlSerializer(data)

        return Response(status=200, data=serializer.data)

    def get_xero_headers(self):
        return {'Authorization': 'Bearer {}'.format(self.integration.access_token),
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Xero-Tenant-Id': self.get_tenant_id()}

    def generate_invoices(self):
        invoices_to_submit = []

        # Create Post Data to send to xero
        # The AccountCode value is based on the label and warm_call transfer
        # Checks in this order - if sold and warm_call_transfer -> if sold -> if warm_call_transfer
        # TODO: Need to come back to how we're setting Account Code Eventually for new partners
        for invoice in self.invoices:
            invoices_to_submit.append(
                {
                    "Type": xero_constants.XERO_INVOICE_TYPE,
                    "Contact": {
                        "ContactID": invoice.billing_id + '3232'
                    },
                    "DateString": invoice.created_at.isoformat(),
                    "DueDateString": invoice.created_at.isoformat(),
                    "Status": xero_constants.XERO_INVOICE_STATUS,
                    "LineItems": [
                        {
                            "Description": line_item.subject.name,
                            "Quantity": line_item.quantity,
                            "UnitAmount": int(line_item.price) if line_item.label == 'sold' else -int(line_item.price),
                            "TaxType": "NONE",
                            "AccountCode": xero_constants.XERO_WCT
                            if line_item.label == 'sold' and line_item.subject.inherited_warm_call_transfer
                            else xero_constants.XERO_STANDARD if line_item.label == 'sold'
                            else xero_constants.XERO_REFUSALS_WCT if line_item.subject.inherited_warm_call_transfer
                            else xero_constants.XERO_REFUSALS_STANDARD
                        } for line_item in invoice.items.all()]
                }
            )

        invoice_request_data = json.dumps({"Invoices": invoices_to_submit})
        xero_response = requests.post('{}Invoices?summarizeErrors=True'.format(xero_constants.XERO_BASE_URL),
                                      headers=self.get_xero_headers(),
                                      data=invoice_request_data)
        parsed_response = xero_response.json()

        if xero_response.status_code == 200:
            self.invoices.update(is_draft=False)
            return Response(status=200, data=parsed_response)
        else:
            xero_error_data = {'response_data': parsed_response, 'request_data': invoice_request_data}
            BillingIntegrationError.objects.create(integration=self.integration, error=xero_error_data)
            return Response(status=xero_response.status_code, data={'xero_error': parsed_response})
