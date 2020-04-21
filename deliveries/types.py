import requests

from deliveries.response_parsers import Proton


class BaseDelivery:
    def __init__(self, lead_data, buyer_delivery):
        self.lead_data = lead_data
        self.target = buyer_delivery.target
        self.response_parser = buyer_delivery.response_parser
        self.delivery = buyer_delivery
        self.response = None
        self.request = None
        self.parsed_response = None
        self.exception = None
        self.success = False

    def deliver(self):
        raise NotImplementedError('The subclass must override this method.')

    @classmethod
    def label(cls):
        return cls.__name__


class HttpPostDelivery(BaseDelivery):
    def deliver(self):
        try:
            self.response = requests.post(self.target, data=self.lead_data)
            self.request = {'body': self.response.request.body,
                            'url': self.response.request.url}
            response_parser = eval(self.response_parser)()
            self.success, self.parsed_response = response_parser.parse(self.response)
        except Exception as e:
            self.exception = e

        return self
