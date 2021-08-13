import random
import string

from django.db import models
from django.conf import settings

from billing import constants as billing_constants
from billing.controllers.xero import constants as xero_constants
from neutron.mixins import TimestampMixin
from organizations.models import Domain

# TODO update bill and invoice to Payable and receivable
# TODO add contracts M2M field back into bill and invoice - return all existing draft bills for a given month when
#  making a request
class BillBaseModel(TimestampMixin, models.Model):
    billing_id = models.CharField(max_length=255, null=True, blank=True)
    generator = models.ForeignKey('accounts.User',
                                  on_delete=models.SET_NULL,
                                  null=True, blank=True)
    # ONLY used by the backend to determine if a bill with given contracts and date already exists
    contracts = models.JSONField(blank=True, null=True)
    amount = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    is_draft = models.BooleanField(default=True)
    status = models.CharField(max_length=50, choices=billing_constants.BILL_STATUSES,
                              default=billing_constants.BILL_PENDING_STATUS)
    billing_month = models.DateField()


class LineItemBaseModel(TimestampMixin, models.Model):
    contract_name = models.CharField(max_length=255)
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    amount = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    label = models.CharField(max_length=255, choices=billing_constants.LINE_ITEM_TYPES,
                             default=billing_constants.TYPE_SOLD)


class Bill(BillBaseModel):
    pass


class BillLineItem(LineItemBaseModel):
    bill = models.ForeignKey(Bill, related_name='items', on_delete=models.CASCADE)


class Invoice(BillBaseModel):
    pass


class InvoiceLineItem(LineItemBaseModel):
    invoice = models.ForeignKey(Invoice, related_name='items', on_delete=models.CASCADE)
    # lead_type = models.CharField('Lead Types', max_length=20, blank=True, null=True,
    #                              choices=contract_constants.PARTNER_CHOICES)
