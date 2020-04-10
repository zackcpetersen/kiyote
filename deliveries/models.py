from django.db import models


class BuyerDelivery(models.Model):
    type = models.CharField(choices=None)  # dynamic constant for all for delivery classes
    target = models.CharField()
    # headers = models.TextField(null=True)
