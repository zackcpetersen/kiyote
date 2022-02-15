import random
import string

from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

from accounts.mixins import UserChangeLogMixin
from billing import constants as billing_constants
from billing.integration_controllers.xero import constants as xero_constants
from neutron.mixins import TimestampMixin
from organizations.models import Domain
from partners.constants import PATH_CHOICES


class InvoiceBaseModel(TimestampMixin, UserChangeLogMixin, models.Model):
    billing_id = models.CharField(max_length=255, null=True, blank=True)
    generator = models.ForeignKey('accounts.User',
                                  on_delete=models.SET_NULL,
                                  null=True, blank=True)
    amount = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    is_draft = models.BooleanField(default=True)
    status = models.CharField(max_length=50, choices=billing_constants.BILL_STATUSES,
                              default=billing_constants.BILL_PENDING_STATUS)
    billing_month = models.DateTimeField()

    def get_invoice_type(self):
        if hasattr(self, 'payable'):
            return self.payable
        elif hasattr(self, 'receivable'):
            return self.receivable
        return None


class LineItemBaseModel(TimestampMixin, UserChangeLogMixin, models.Model):
    quantity = models.IntegerField()
    price = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    amount = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    label = models.CharField(max_length=255, choices=billing_constants.LINE_ITEM_TYPES,
                             default=billing_constants.TYPE_SOLD)

    # Because we can't make foreign keys to Contract, we're using this to make leads to Buyer or Partner
    subject_content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    subject_id = models.PositiveIntegerField()
    subject = GenericForeignKey(ct_field='subject_content_type',
                                fk_field='subject_id')

    class Meta:
        abstract = True


class Payable(InvoiceBaseModel):
    contracts = models.ManyToManyField('partners.PartnerContract')


class PayableLineItem(LineItemBaseModel):
    invoice = models.ForeignKey(Payable, related_name='items', on_delete=models.CASCADE)


class Receivable(InvoiceBaseModel):
    contracts = models.ManyToManyField('buyers.BuyerContract')


class ReceivableLineItem(LineItemBaseModel):
    invoice = models.ForeignKey(Receivable, related_name='items', on_delete=models.CASCADE)
    lead_type = models.CharField('Lead Types', max_length=20, blank=True,
                                 null=True, choices=PATH_CHOICES)


class BaseBillingIntegration(models.Model):
    integration_name = models.CharField(max_length=255, unique=True)

    def get_type_integration(self):
        if hasattr(self, 'xeroclientcredentials'):
            return self.xeroclientcredentials
        return ValueError('You must subclass the base billing integration')


class XeroClientCredentials(BaseBillingIntegration):
    client_id = models.CharField(max_length=255, unique=True)
    client_secret = models.CharField(max_length=255)

    # Nothing below should be seen or edited by user
    controller = models.CharField(max_length=255, editable=False)
    redirect_url = models.URLField(max_length=500, editable=False)
    state = models.CharField(max_length=255, editable=False)
    login_url = models.URLField(max_length=500, editable=False)

    # Generated in authenticate method, temporary access_token for Xero access
    access_token = models.CharField(max_length=2000, blank=True, null=True, editable=False)
    refresh_token = models.CharField(max_length=2000, blank=True, null=True, editable=False)
    access_token_expires = models.DateTimeField(blank=True, null=True, editable=False)

    def save(self, *args, **kwargs):
        """
        See XeroIntegrationController.authenticate() for more details
        """
        if not self.state:
            self.state = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        if not self.controller:
            self.controller = 'XeroIntegrationController'
        if not self.redirect_url:
            url = Domain.objects.filter(is_primary=True).first().domain  # TODO could switch this to self.domain.frontend_url
            if settings.ENV == settings.ENV_DEVELOPMENT:
                url = '{}:{}'.format(url, settings.DEBUG_PORT)
            self.redirect_url = 'http://{}/api/xero-redirect/'.format(url)
        if self.client_id and self.redirect_url and self.state:
            self.login_url = xero_constants.XERO_USER_AUTHORIZATION_URL.format(
                client_id=self.client_id, redirect_url=self.redirect_url, state=self.state)
        super(XeroClientCredentials, self).save(*args, **kwargs)

    # TODO revoke access on deletion of integration
    # def delete(self, using=None, keep_parents=False):
        # pass


class BillingIntegrationError(TimestampMixin, models.Model):
    integration = models.ForeignKey(
        BaseBillingIntegration, related_name='integration_errors', on_delete=models.CASCADE)
    error = models.JSONField(default=dict)

