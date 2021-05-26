from integrations.controllers.base_controller import BaseIntegrationController
from integrations.controllers.leadhoop import constants as leadhoop_constants


class LeadHoopController(BaseIntegrationController):
    def get_field_mappings(self):
        return leadhoop_constants.LEADHOOP_MAPPINGS

    def static_params(self):
        return self.fields.update({
            'partner_code': self.api_integration.api_partner_code,
        })

    def create_headers(self):
        username = self.api_integration.api_username
        password = self.api_integration.api_password
        b54_encoded = self.base64_encode('{}:{}'.format(username, password)).decode('utf-8')
        return {'Authorization': 'Basic {}'.format(b54_encoded)}

    def search(self):
        self.post_request(
            url=self.api_integration.search_url,
            data=self.fields,
            headers=self.create_headers(),
            timeout=self.api_integration.timeout)

    def parse_search_results(self):
        super(LeadHoopController, self).parse_search_results()
        if self.parsed_response and self.parsed_response.get('search'):
            self.has_results = bool(self.parsed_response['search'].get('offers'))
