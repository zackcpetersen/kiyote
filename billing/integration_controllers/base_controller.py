import json
import requests

from django.conf import settings

from billing import exceptions as billing_exceptions
from billing.models import BillingIntegrationError


class BaseBillingIntegrationController:
    def __init__(self, form_data, *args, **kwargs):
        self.form_data = form_data
        self.integration = self.form_data.get('integration')
        self.invoices = self.form_data['invoices']
        self.debug = settings.DEBUG

    def authenticate(self):
        raise NotImplementedError("The subclass must override this method.")

    def generate_invoices(self):
        raise NotImplementedError("The subclass must override this method.")

    @staticmethod
    def get(url, headers):
        return requests.get(url=url, headers=headers)

    @staticmethod
    def post(url, headers, data):
        return requests.post(url=url, headers=headers, data=data)

    @staticmethod
    def parse_response(response, integration, location):
        try:
            parsed_response = response.json()
            return parsed_response
        except json.JSONDecodeError:
            error = {location: response.content.decode('utf-8'),
                     'status_code': response.status_code}
            error_instance = BillingIntegrationError.objects.create(integration=integration, error=error)
            raise billing_exceptions.IntegrationErrorException(error_instance)
