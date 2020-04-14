from django.db import models

from deliveries import BUYER_DELIVERY_METHODS


class BuyerDelivery(models.Model):
    type = models.CharField(max_length=255, choices=BUYER_DELIVERY_METHODS)
    target = models.CharField(max_length=255)
    buyer_contract = models.ForeignKey('buyers.BuyerContract', on_delete=models.PROTECT)
    # headers = models.TextField(null=True)
