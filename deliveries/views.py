import requests

from deliveries.response_parsers import Proton


class BaseDelivery:
    def __init__(self, lead_data, buyer_delivery):
        self.lead_data = lead_data
        self.target = buyer_delivery.target
        self.response_parser = buyer_delivery.response_parser
        self.delivery = buyer_delivery

    def deliver(self):
        raise NotImplementedError('The subclass must override this method.')

    @classmethod
    def label(cls):
        return cls.__name__


class HttpPostDelivery(BaseDelivery):
    def deliver(self):
        try:
            response = requests.post(self.target, data=self.lead_data)
            response_parser = eval(self.response_parser)()
            return response_parser.parse(response)
        except Exception as e:
            return e, False
