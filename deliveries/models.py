from django.db import models


class BuyerDelivery(models.Model):
    type = models.CharField(max_length=255, choices=None)  # dynamic constant for all delivery classes
    target = models.CharField(max_length=255)
    # headers = models.TextField(null=True)
