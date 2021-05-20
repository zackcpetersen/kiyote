from django.db import models

from buyers.response_parsers import BUYER_RESPONSE_PARSERS
from deliveries import BUYER_DELIVERY_METHODS
from integrations.response_parsers import API_RESPONSE_PARSERS
from neutron.mixins import TimestampMixin


class Deliveries(TimestampMixin, models.Model):
    target = models.CharField(max_length=255)
    test_target = models.CharField(max_length=255, blank=True, null=True)
    headers = models.JSONField(null=True, blank=True)
    type = models.CharField(max_length=255, choices=BUYER_DELIVERY_METHODS)


class BuyerDelivery(Deliveries):
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       on_delete=models.PROTECT,
                                       related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=BUYER_RESPONSE_PARSERS)


class ApiDelivery(Deliveries):
    api_contract = models.ForeignKey('integrations.ApiIntegrationContract',
                                     on_delete=models.CASCADE,
                                     related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=API_RESPONSE_PARSERS)
