from billing.integration_controllers.xero.xero_controller import XeroIntegrationController
from billing.integration_controllers.xero import test_constants
from billing.integration_controllers.xero import constants
from neutron.test_utils import MockResponse


class TestXeroController(XeroIntegrationController):
    def get(self, url, headers):
        if url == constants.XERO_CONNECTIONS_ENDPOINT:
            return MockResponse(request=test_constants.XERO_CONNECTIONS_EXAMPLE_RESPONSE, status_code=200)

    def post(self, url, headers, data):
        if url == constants.XERO_REQUEST_AUTHORIZATION_URL:
            return MockResponse(request=test_constants.XERO_TOKEN_EXAMPLE_RESPONSE)
        elif url == '{}Invoices?summarizeErrors=True'.format(self.base_url):
            return MockResponse(request={'invoice_constant': test_constants.XERO_INVOICE_EXAMPLE_RESPONSE, 'invoice_data': data}, status_code=200)
        return None
