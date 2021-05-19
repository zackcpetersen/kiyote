from integrations.controllers.base_controller import BaseIntegrationController
from integrations.controllers.leadhoop import constants as leadhoop_constants


class LeadHoopController(BaseIntegrationController):
    def get_field_mappings(self):
        return leadhoop_constants.LEADHOOP_MAPPINGS

    def static_params(self):
        # TODO make this happen on the frontend - use form from contract? vertical?
        return self.fields.update({
            'call_center_dba': 'Grand Edu',
            'outbound_company': '2Grand Media',
            'partner_code': self.api_integration.api_partner_code,
            # 'lead[age]': self.convert_age(mapped_search_fields.get('dob'))})
        })

    def create_headers(self):
        username = self.api_integration.api_username
        password = self.api_integration.api_password
        b54_encoded = self.base64_encode('{}:{}'.format(username, password)).decode('utf-8')
        return {'Authorization': 'Basic {}'.format(b54_encoded)}

    def search(self):
        # TODO move to base controller? Use existing delivery?
        self.post_request(
            url=self.api_integration.search_url,
            data=self.fields,
            headers=self.create_headers(),
            timeout=self.api_integration.timeout)

    def parse_search_results(self):
        # TODO move to base controller?
        try:
            self.parsed_response = self.results_to_json(self.response)
        except (ValueError, AttributeError) as e:
            self.errors.append({
                'parse_search_results': {
                    'exception': str(e), 'raw_response': self.response
                }
            })
