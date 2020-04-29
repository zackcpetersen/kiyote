from django.db import models
from django.contrib.postgres.fields import JSONField

from deliveries import BUYER_DELIVERY_METHODS
from deliveries.response_parsers import RESPONSE_PARSERS


class BuyerDelivery(models.Model):
    type = models.CharField(max_length=255, choices=BUYER_DELIVERY_METHODS)
    response_parser = models.CharField(max_length=255, choices=RESPONSE_PARSERS)
    target = models.CharField(max_length=255)
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       on_delete=models.PROTECT,
                                       related_name='deliveries')
    headers = JSONField(null=True, blank=True)
