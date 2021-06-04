import requests

from deliveries import constants

# BELOW IMPORTS MUST STAY
from buyers.response_parsers import MockResponseParser, Proton


class BaseDelivery:
    def __init__(self, lead_data, buyer_delivery, timeout=5, testing=False):
        self.lead_data = lead_data
        self.target = buyer_delivery.target
        self.response_parser = buyer_delivery.response_parser
        self.delivery = buyer_delivery
        self.response = None
        self.request = None
        self.timeout = timeout
        self.parsed_response = None
        self.exception = None
        self.success = False

        if testing and buyer_delivery.test_target:
            self.target = buyer_delivery.test_target

    def deliver(self):
        raise NotImplementedError('The subclass must override this method.')

    def parse_request(self):
        return {
            'url': self.response.request.url,
            'body': self.response.request.body
        }

    @classmethod
    def label(cls):
        return cls.__name__


class HttpPostDelivery(BaseDelivery):
    def deliver(self):
        try:
            self.response = requests.post(self.target, data=self.lead_data,
                                          headers=self.delivery.headers,
                                          timeout=self.timeout)
            self.request = self.parse_request()
            response_parser = eval(self.response_parser)()
            self.parsed_response = response_parser.parse(self.response)
            self.success = response_parser.is_successful(self.parsed_response)
        except requests.exceptions.Timeout as e:
            self.exception = e
        except Exception as e:
            self.exception = e
        return self


class MockHttpPostDelivery(BaseDelivery):
    def deliver(self):
        self.response = constants.mock_response
        self.request = constants.mock_request
        response_parser = eval(self.response_parser)()
        self.parsed_response = response_parser.parse(self.response)
        self.success = response_parser.is_successful(self.parsed_response)
        return self
