import json

from integrations.controllers.base_controller import BaseIntegrationController
from integrations.controllers.leadcurrent import constants as leadcurrent_constants


class LeadCurrentController(BaseIntegrationController):
    def pre_submit(self):
        ping_params = {'accesskey': self.fields['accesskey'],
                       'search_result_identifier': self.fields['search_result_identifier'],
                       'answers': []}
        questions = {**self.fields['answers']}
        self.collect_custom_questions(questions)

        formatted_custom_questions = self.format_custom_questions(questions)
        ping_params['answers'] = formatted_custom_questions
        self.fields['answers'] = formatted_custom_questions

        self.pre_ping(ping_params)
        parsed_response = self.parse_response()
        if parsed_response.get('ping_passed'):
            self.successful = True
        self.extra_data = parsed_response

    def collect_custom_questions(self, questions):
        for key, val in self.fields.items():
            if key not in leadcurrent_constants.LEAD_CURRENT_STATIC_FIELDS:
                questions[key] = self.fields[key]

    def format_custom_questions(self, answers):
        formatted_answers = []
        for key, val in answers.items():
            if self.fields.get(key):
                self.fields.pop(key)
            formatted_answers.append({'question_key': key,
                                      'question_val': val})
        return formatted_answers

    def pre_ping(self, ping_params):
        self.response = self.post_request(
            self.api_integration.ping_url,
            data=json.dumps(ping_params),
            headers=self.api_integration.api_headers,
            timeout=self.api_integration.timeout)

    def get_field_mappings(self):
        return leadcurrent_constants.LEAD_CURRENT_FIELD_MAPPINGS

    def map_search_fields(self, search_fields):
        super(LeadCurrentController, self).map_search_fields(search_fields)
        self.static_params()
        self.map_formatted_search_fields()
        self.nest_dict()

    def static_params(self):
        self.fields.update({'accesskey': self.api_integration.access_key,
                            'traffic_url': self.fields.get('search_url')})

    def search(self):
        self.response = self.post_request(
            url=self.api_integration.search_url,
            data=json.dumps(self.fields),
            headers=self.api_integration.api_headers,
            timeout=self.api_integration.timeout)
        self.parse_request_body()

        if self.response:
            # self.parsed response gets overridden in `get_results()`
            # saving to extra data here to be added to the model in search view
            parsed_search_response = self.parse_response()
            self.parsed_response = parsed_search_response
            self.extra_data['search_response'] = parsed_search_response
            self.get_results()
            self.check_results()

    def get_results(self):
        if self.parsed_response and isinstance(self.parsed_response, dict):
            results_response = self.post_request(url=self.api_integration.results_url,
                                                 data=json.dumps(self.parsed_response),
                                                 headers=self.api_integration.api_headers,
                                                 timeout=self.api_integration.timeout)
            self.parsed_response = self.results_to_json(results_response)

    def parse_request_body(self):
        if hasattr(self.response, 'request'):
            request_body = self.response.request.body
            try:
                self.parsed_request_body = json.loads(request_body)
            except AttributeError:
                self.parsed_request_body = request_body

    def map_formatted_search_fields(self):
        field_mappings = leadcurrent_constants.LEAD_CURRENT_FORMATTED_FIELD_MAPPINGS
        mapped_search_fields = {}
        for key, value in self.fields.items():
            map_key = field_mappings.get(key)
            if map_key:
                if isinstance(map_key, list):
                    for k in map_key:
                        mapped_search_fields[k] = value
                else:
                    mapped_search_fields[map_key] = value

        self.fields = mapped_search_fields

    def nest_dict(self):
        result = {}
        for key, value in self.fields.items():
            self._nest_dict_rec(key, value, result)
        self.fields = result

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

    def check_results(self):
        self.has_results = bool(self.parsed_response) and not isinstance(self.parsed_response, str)
