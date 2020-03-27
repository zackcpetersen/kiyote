from django.db import models

from caps.models import Caps
from forms.models import Form


class PartnerContractFormMixin(models.Model):
    form = models.OneToOneField(Form, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='partner_contract')

    class Meta:
        abstract = True


class PartnerContractSuppressionMixin:
    def is_suppressed(self, buyer_contract):
        return self.buyer_contract_relation.filter(buyer_contract=buyer_contract, suppressed=True).exists()


class BuyerContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='partner_contract')
