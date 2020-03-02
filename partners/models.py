from django.db import models

from contracts.models import Contract
from forms.models import Form
from partners.mixins import PartnerContractFormMixin


class PartnerContract(PartnerContractFormMixin, Contract):
    name = models.CharField(max_length=255, verbose_name='Partner Contract Name')

    def __str__(self):
        return 'Partner Contract: {}'.format(self.name)


class Campaign(models.Model):
    contract = models.ForeignKey(PartnerContract, on_delete=models.PROTECT)

    name = models.CharField(max_length=255, verbose_name='Campaign Name')
    code = models.CharField(max_length=255, verbose_name='Campaign Code')

    def __str__(self):
        return 'Campaign {}'.format(self.name)

