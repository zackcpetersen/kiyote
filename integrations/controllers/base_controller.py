import base64
import json
import requests

from django.conf import settings


class BaseIntegrationController:
    def __init__(self, search_fields, contract):
        self.errors = []
        self.contract = contract
        self.api_integration = self.contract.apiintegration.api_name
        self.mapped_search_fields = self.map_search_fields(search_fields)
        self.fields = self.convert_fields(self.mapped_search_fields)
        self.is_testing()
        self.static_params()
        self.response = None
        self.parsed_response = None

        # self.search()
        self.parse_search_results()

    # Below methods must be implemented in each controller
    def search(self):
        raise NotImplementedError()

    def get_field_mappings(self):
        raise NotImplementedError()

    def static_params(self):
        raise NotImplementedError()

    def parse_search_results(self):
        raise NotImplementedError()

    def map_search_fields(self, search_fields):
        mappings = self.get_field_mappings()
        mapped_fields = {}
        for key, val in search_fields.items():
            mapped_key = mappings.get(key)
            if mapped_key:
                mapped_fields[mapped_key] = val
        return mapped_fields

    def convert_fields(self, mapped_fields):
        converted_fields = {}
        for key, val in mapped_fields.items():
            try:
                converted_val = getattr(self, 'convert_{}'.format(key))(val)
                converted_fields.update({key: converted_val})
            except AttributeError:
                # TODO add to errors? Send email?
                pass

        return mapped_fields.update(converted_fields) if converted_fields else mapped_fields

    def is_testing(self):
        # TODO could look at contract status as well
        if settings.DEBUG:
            self.fields['test'] = True

    def post_request(self, url, data, headers, timeout):
        try:
            self.response = requests.post(
                url, data=data, headers=headers, timeout=timeout)
        except requests.exceptions.Timeout as e:
            self.errors.append({'post_request_timeout': str(e)})
        except Exception as e:
            self.errors.append({'post_request': str(e)})

    def base64_encode(self, raw_str):
        byte_str = raw_str.encode('ascii')
        return base64.b64encode(byte_str)

    @staticmethod
    def results_to_json(search_results):
        if isinstance(search_results, requests.models.Response):
            return search_results.json()
        else:
            return json.loads(search_results)
