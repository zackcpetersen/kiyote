import json
import logging
import requests
import urllib.parse

from django.conf import settings

from contracts import constants as contract_constants


class BaseIntegrationController:
    def __init__(self, fields, contract=None, integration=None, search=True):
        """
        Pass `fields` and `contract` for search
        - or -
        `fields`, `integration`, and `search=False` for submit
        """
        self.errors = []
        self.extra_data = {}
        self.parsed_request_body = None
        self.response = None
        self.parsed_response = None
        self.successful = False

        if search:
            # Search
            if not fields or not contract:
                raise ValueError('Search requires `search_fields` and `contract`')
            self.has_results = False
            self.contract = contract
            self.api_integration = self.contract.apiintegration.integration_type
            self.map_search_fields(fields)
            self.search()
            self.check_successful()
        else:
            # Submit
            if not integration or not fields:
                raise ValueError('Submit requires `search_fields` and `integration`')
            self.api_integration = integration
            self.fields = fields
            self.pre_submit()

    # Below methods must be implemented in each controller
    def search(self):
        raise NotImplementedError()

    def pre_submit(self):
        raise NotImplementedError()

    def get_field_mappings(self):
        # Return APIs field mappings for our search fields
        raise NotImplementedError()

    def static_params(self):
        # Add any hardcoded params to self.fields
        raise NotImplementedError()

    def parse_response(self):
        # Can override for custom functionality
        return self.results_to_json(self.response)

    def check_results(self):
        # Use to set self.has_results to True or False
        raise NotImplementedError()

    def check_successful(self):
        # Can override for custom functionality
        if hasattr(self.response, 'status_code') and self.response.ok:
            self.successful = True

    def map_search_fields(self, search_fields):
        mappings = self.get_field_mappings()
        mapped_fields = {}
        for key, val in search_fields.items():
            mapped_key = mappings.get(key)
            if mapped_key:
                mapped_fields[mapped_key] = val
        self.fields = mapped_fields

    def is_testing(self):
        # TODO self.contract.inherited_status causes issues in threading
        #  API contracts don't currently inherit, so we'll use self.contract.status for now
        if settings.DEBUG or self.contract.status == contract_constants.STATUS_TESTING:
            self.fields['test'] = True

    def post_request(self, url, data, headers, timeout):
        try:
            return requests.post(
                url, data=data, headers=headers, timeout=timeout)
        except requests.exceptions.Timeout as e:
            self.errors.append(
                {'post_request': str(e), 'url': url, 'data': data, 'controller': self.__class__.__name__})
            logging.error('post_request error, error: {} \n url: {} \n data: {} \n controller: {}'.format(e, url, data,
                                                                                                          self.__class__.__name__))
        except Exception as e:
            self.errors.append(
                {'post_request': str(e), 'url': url, 'data': data, 'controller': self.__class__.__name__})
            logging.error('post_request error, error: {} \n url: {} \n data: {} \n controller: {}'.format(e, url, data,
                                                                                                          self.__class__.__name__))

    def results_to_json(self, search_results):
        try:
            return search_results.json()
        except json.JSONDecodeError:
            self.errors.append({'JSONDecodeError': search_results.text})
            logging.error('JSONDecodeError, {}'.format(search_results))
            return search_results.text

    def parse_request_body(self):
        if hasattr(self.response, 'request'):
            request_body = self.response.request.body
            try:
                self.parsed_request_body = urllib.parse.parse_qs(request_body)
            except AttributeError:
                self.parsed_request_body = request_body
