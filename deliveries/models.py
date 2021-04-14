from django.db import models

from deliveries import BUYER_DELIVERY_METHODS
from deliveries.response_parsers import RESPONSE_PARSERS


class BuyerDelivery(models.Model):
    type = models.CharField(max_length=255, choices=BUYER_DELIVERY_METHODS)
    response_parser = models.CharField(max_length=255, choices=RESPONSE_PARSERS)
    target = models.CharField(max_length=255)
    test_target = models.CharField(max_length=255, blank=True, null=True)
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       on_delete=models.PROTECT,
                                       related_name='deliveries')
    headers = models.JSONField(null=True, blank=True)
