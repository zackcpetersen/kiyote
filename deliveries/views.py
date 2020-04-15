import requests

from deliveries.response_parsers import Proton


class BaseDelivery:
    def __init__(self, lead, buyer_delivery):
        self.lead = lead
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
        # mapping needs to happen somewhere else
        data = {
            'first_name': self.lead.data.get('first_name'),
            'last_name': self.lead.data.get('last_name'),
            'email': self.lead.data.get('email'),
            'address': self.lead.data.get('address'),
            'city': self.lead.data.get('city'),
            'state': self.lead.data.get('state'),
            'postal_code': self.lead.data.get('postal_code'),
            'phone': self.lead.data.get('phone'),
            'hs_grad_year': self.lead.data.get('hs_grad_year'),
            'military_status': self.lead.data.get('military_status'),
            'adid': self.lead.data.get('adid'),
            'education_level': self.lead.data.get('education_level'),
            'offer_id': self.lead.data.get('offer_id'),
        }

        response = requests.post(self.target, data=data)
        response_parser = eval(self.response_parser)()
        return response_parser.parse(response)
