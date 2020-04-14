from django.shortcuts import render
import requests


class BaseDelivery(object):
    def __init__(self, lead, buyer_delivery):
        self.lead = lead
        self.offer = self.lead.offer
        self.contract = self.offer.contract
        self.delivery = buyer_delivery

    def deliver(self):
        raise NotImplementedError('The subclass must override this method.')


class HttpPostDelivery(BaseDelivery):
    def deliver(self, target):
        response = requests.post(target)
        return response

    # TODO keeping this here in case we change the __init__ BUYER_DELIVERY_METHODS
    # @classmethod
    # def label(cls):
    #     return cls.__name__
