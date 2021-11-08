from integrations.controllers.base_controller import BaseIntegrationController
from integrations.controllers.leadhoop import constants as leadhoop_constants
from neutron.utils import base64_encode


class LeadHoopController(BaseIntegrationController):
    def pre_submit(self):
        pass

    def get_field_mappings(self):
        return leadhoop_constants.LEADHOOP_MAPPINGS

    def map_search_fields(self, search_fields):
        super(LeadHoopController, self).map_search_fields(search_fields)
        self.is_testing()
        self.static_params()

    def static_params(self):
        self.fields.update({
            'partner_code': self.api_integration.api_partner_code,
        })

    def create_headers(self):
        username = self.api_integration.api_username
        password = self.api_integration.api_password
        b64_encoded = base64_encode('{}:{}'.format(username, password)).decode('utf-8')
        return {'Authorization': 'Basic {}'.format(b64_encoded)}

    def search(self):
        self.response = self.post_request(
            url=self.api_integration.search_url,
            data=self.fields,
            headers=self.create_headers(),
            timeout=self.api_integration.timeout)
        self.parse_request_body()

    def parse_response(self):
        self.parsed_response = super(LeadHoopController, self).parse_response()
        if self.parsed_response and self.parsed_response.get('search'):
            self.has_results = bool(self.parsed_response['search'].get('offers'))
