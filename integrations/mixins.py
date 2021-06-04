from django.db import models

from caps.mixins import ContractCapsMixin
from caps.models import Caps
from integrations import exceptions as integration_exceptions


class ApiIntegrationContractCapsMixin(models.Model, ContractCapsMixin):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True,
                                default=None,
                                related_name='%(class)s')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(ApiIntegrationContractCapsMixin, self).save(*args, **kwargs)


class ApiIntegrationContractChannelMixin(models.Model):
    channels = models.ManyToManyField('partners.Channel', blank=True)

    class Meta:
        abstract = True

    def check_channels(self, partner_contract):
        if self.channels.filter(partnercontract=partner_contract).exists():
            return True, []
        return False, [integration_exceptions.ApiIntegrationChannelRestrictedException(
            partner_contract, self)]
