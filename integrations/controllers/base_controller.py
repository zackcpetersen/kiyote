import base64
import json
import requests
import urllib.parse

from django.conf import settings

from contracts import constants as contract_constants


class BaseIntegrationController:
    def __init__(self, search_fields, contract):
        self.errors = []
        self.contract = contract
        self.api_integration = self.contract.apiintegration.api_name
        self.fields = self.map_search_fields(search_fields)
        self.is_testing()
        self.static_params()
        self.parsed_request_body = None
        self.response = None
        self.parsed_response = None
        self.has_results = False
        self.successful = False

        self.search()
        self.parse_request_body()
        self.parse_search_results()
        self.is_successful()

    # Below methods must be implemented in each controller
    def search(self):
        raise NotImplementedError()

    def get_field_mappings(self):
        raise NotImplementedError()

    def static_params(self):
        raise NotImplementedError()

    def parse_search_results(self):
        # Can override for custom functionality
        try:
            self.parsed_response = self.results_to_json(self.response)
        except (ValueError, AttributeError) as e:
            self.errors.append({
                'parse_search_results': {
                    'exception': str(e), 'raw_response': self.response
                }
            })

    def map_search_fields(self, search_fields):
        mappings = self.get_field_mappings()
        mapped_fields = {}
        for key, val in search_fields.items():
            mapped_key = mappings.get(key)
            if mapped_key:
                mapped_fields[mapped_key] = val
        return mapped_fields

    def is_testing(self):
        if settings.DEBUG or self.contract.inherited_status == contract_constants.STATUS_TESTING:
            self.fields['test'] = True

    def post_request(self, url, data, headers, timeout):
        try:
            self.response = requests.post(
                url, data=data, headers=headers, timeout=timeout)
        except requests.exceptions.Timeout as e:
            self.errors.append({'post_request_timeout': str(e)})
        except Exception as e:
            self.errors.append({'post_request': str(e)})

    @staticmethod
    def base64_encode(raw_str):
        byte_str = raw_str.encode('ascii')
        return base64.b64encode(byte_str)

    @staticmethod
    def results_to_json(search_results):
        if isinstance(search_results, requests.models.Response):
            return search_results.json()
        else:
            return json.loads(search_results)

    def parse_request_body(self):
        if hasattr(self.response, 'request'):
            request_body = self.response.request.body
            try:
                self.parsed_request_body = urllib.parse.parse_qs(request_body)
            except AttributeError:
                self.parsed_request_body = request_body

    def is_successful(self):
        # Can override for custom functionality
        if hasattr(self.response, 'status_code') and self.response.ok:
            self.successful = True
