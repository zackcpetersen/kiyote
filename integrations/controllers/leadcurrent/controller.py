import json

from integrations.controllers.base_controller import BaseIntegrationController
from integrations.controllers.leadcurrent import constants as leadcurrent_constants


class LeadCurrentController(BaseIntegrationController):
    def submit(self):
        pass

    def get_field_mappings(self):
        return leadcurrent_constants.LEAD_CURRENT_FIELD_MAPPINGS

    def map_search_fields(self, search_fields):
        initial_mappings = super(LeadCurrentController, self).map_search_fields(search_fields)
        self.static_params(initial_mappings)
        mapped_fields = self.map_formatted_search_fields(initial_mappings)
        return self.nest_dict(mapped_fields)

    def static_params(self, fields):
        fields.update({'accesskey': self.api_integration.access_key,
                       'traffic_url': fields.get('search_url')})

    def search(self):
        self.post_request(
            url=self.api_integration.search_url,
            data=json.dumps(self.fields),
            headers=self.api_integration.api_headers,
            timeout=self.api_integration.timeout)

    def parse_response(self):
        pass

    def map_formatted_search_fields(self, initial_mappings):
        field_mappings = leadcurrent_constants.LEAD_CURRENT_FORMATTED_FIELD_MAPPINGS
        mapped_search_fields = {}
        for key, value in initial_mappings.items():
            map_key = field_mappings.get(key)
            if map_key:
                if isinstance(map_key, list):
                    for k in map_key:
                        mapped_search_fields[k] = value
                else:
                    mapped_search_fields[map_key] = value

        return mapped_search_fields

    def nest_dict(self, search_fields):
        result = {}
        for key, value in search_fields.items():
            self._nest_dict_rec(key, value, result)
        return result

    def _nest_dict_rec(self, key, value, out):
        """
        converts a key: val pair, such as 'prospect-military-status: True' and turns it into a dict like so:
        'prospect': {'military-status': True}
        This is the required formatting for the leadcurrent search API
        """
        key, *rest = key.split('-', 1)
        if rest:
            self._nest_dict_rec(rest[0], value, out.setdefault(key, {}))
        else:
            out[key] = value
