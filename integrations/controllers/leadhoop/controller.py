import json
import requests

from integrations.controllers.base_controller import BaseIntegrationController
from integrations.controllers.leadhoop import constants as leadhoop_constants


class LeadHoopController(BaseIntegrationController):
    @staticmethod
    def submit(api_integration, submit_fields):
        headers = LeadHoopController.create_headers(api_integration.api_name)
        response = requests.post(url=api_integration.submit_url,
                                 data=submit_fields, headers=headers)
        try:
            parsed_response = response.json()
        except json.JSONDecodeError:
            parsed_response = response.content
        return parsed_response

    def get_field_mappings(self):
        return leadhoop_constants.LEADHOOP_MAPPINGS

    def static_params(self):
        self.fields.update({
            'partner_code': self.api_integration.api_partner_code,
        })

    @staticmethod
    def create_headers(api_integration):
        username = api_integration.api_username
        password = api_integration.api_password
        b54_encoded = BaseIntegrationController.base64_encode(
            '{}:{}'.format(username, password)).decode('utf-8')
        return {'Authorization': 'Basic {}'.format(b54_encoded)}

    def search(self):
        self.post_request(
            url=self.api_integration.search_url,
            data=self.fields,
            headers=self.create_headers(self.api_integration),
            timeout=self.api_integration.timeout)

    def parse_search_results(self):
        super(LeadHoopController, self).parse_search_results()
        if self.parsed_response and self.parsed_response.get('search'):
            self.has_results = bool(self.parsed_response['search'].get('offers'))
