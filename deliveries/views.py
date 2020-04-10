from django.shortcuts import render


class BaseDelivery(object):
    def __init__(self, lead, client_delivery):
        self.lead = lead
        self.offer = self.lead.offer
        self.contract = self.offer.contract
        self.delivery = client_delivery

    def deliver(self):
        raise NotImplementedError('The subclass must override this method.')


class HttpPostDelivery(BaseDelivery):
    def deliver(self):
        url = None
        params = None
        request = None
