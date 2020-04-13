from django.contrib.postgres.fields import JSONField
from django.db import models

from leads import constants as leads_constants


class Lead(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sold_at = models.DateTimeField(null=True)

    data = JSONField(null=True)

    campaign = models.ForeignKey(
        'partners.Campaign', default=None, blank=True, null=True,
        on_delete=models.PROTECT)

    offer = models.ForeignKey(
        'buyers.Offer', null=True, blank=True, on_delete=models.PROTECT)

    def __str__(self):
        return "Lead {} {}".format(
            self.pk, self.data.get('email',
                                   '{} {}'.format(self.data.get('first_name'),
                                                  self.data.get('last_name')
                                                  )))


class Transaction(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=40, choices=leads_constants.TRANSACTION_STATUS_CHOICES)

    lead = models.ForeignKey(Lead, null=True, blank=True,
                             on_delete=models.PROTECT)


class DuplicateTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class GeoTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class FormTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class CapTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class SuppressionTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class GeoTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class DeliveryTransaction(Transaction):
    request = models.TextField(null=True, blank=True)
    response = models.TextField(null=True, blank=True)
