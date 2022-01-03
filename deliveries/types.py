import requests

from deliveries import constants

# LEAVE IMPORTS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from buyers.preprocessors import *
from buyers.response_parsers import *
from integrations.response_parsers import *
from neutron.controllers.email_controller import EmailController


class BaseDelivery:
    def __init__(self, lead_data, delivery, timeout=5, testing=False):
        self.lead_data = lead_data
        self.target = delivery.base_delivery.target
        self.response_parser = delivery.response_parser
        self.delivery = delivery
        self.response = None
        self.request = None
        self.timeout = timeout
        self.parsed_response = None
        self.exception = None
        self.success = False
        self.message = None

        if testing and delivery.test_target:
            self.target = delivery.test_target

    def preprocess(self):
        if self.delivery.preprocessor:
            return eval(self.delivery.preprocessor)().process(lead_data=self.lead_data)
        return self.lead_data

    def deliver(self):
        raise NotImplementedError('The subclass must override this method.')

    def parse_request(self):
        return {
            'url': self.response.request.url,
            'body': self.response.request.body
        }

    def parse_response(self):
        response_parser = eval(self.response_parser)()
        self.parsed_response = response_parser.parse(self.response)
        self.success = response_parser.is_successful(self.parsed_response)
        self.message = response_parser.get_message(self.parsed_response)

    @classmethod
    def label(cls):
        return cls.__name__


class HttpPostDelivery(BaseDelivery):
    def deliver(self):
        try:
            delivery_data = self.preprocess()
            self.response = requests.post(self.target, data=delivery_data,
                                          headers=self.delivery.headers,
                                          timeout=self.timeout)
            self.request = self.parse_request()
            self.parse_response()
        except Exception as e:
            self.exception = e
        return self

    def parse_response(self):
        response_parser = eval(self.response_parser)()
        self.parsed_response = response_parser.parse(self.response)
        self.success = response_parser.is_successful(self.parsed_response)
        self.message = response_parser.get_message(self.parsed_response)


class RawJsonHttpPostDelivery(HttpPostDelivery):
    def deliver(self):
        self.lead_data = json.dumps(self.lead_data)
        return super(RawJsonHttpPostDelivery, self).deliver()


class EmailDelivery(BaseDelivery):
    def deliver(self):
        self.lead_data = self.preprocess()
        subject = self.delivery.headers.get('subject', '{} Lead'.format(self.delivery.buyer_contract.name))
        content = self.prepare_body(self.lead_data)
        self.request = 'To: {0}\nSubject: {1}\n{2}'.format(self.target, subject, content)
        # self.response returns 1 if successful otherwise exception
        self.response = EmailController.send_email(subject=subject, content=content, recipients=[self.target])
        self.parse_response()
        return self

    def parse_response(self):
        response_parser = eval(self.response_parser)()
        self.parsed_response = response_parser.parse(self.response)
        self.success = response_parser.is_successful(self.parsed_response)
        self.exception = response_parser.has_exception(self.parsed_response)

    @classmethod
    def prepare_body(cls, data):
        body = ""
        for field, value in data.items():
            if field == 'timestamp':
                continue
            body += "{}: {}\n".format(field, value)
        return body


class MockHttpPostDelivery(BaseDelivery):
    def deliver(self, response=constants.mock_response):
        self.lead_data = self.preprocess()
        self.response = response
        self.request = constants.mock_request
        response_parser = eval(self.response_parser)()
        self.parsed_response = response_parser.parse(self.response)
        self.success = response_parser.is_successful(self.parsed_response)
        return self
