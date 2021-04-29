from django.db import models

from buyers.mixins import ContractSuppressionMixin, ContractGeosMixin
from contracts.models import Contract
from integrations.mixins import ApiIntegrationContractCapsMixin
from neutron.mixins import TimestampMixin


class ApiIntegration(TimestampMixin, models.Model):
    name = models.CharField(max_length=255,
                            verbose_name='Api Integration Name')
    timeout = models.PositiveSmallIntegerField(
        default=10, max_length=2,
        help_text='The longest you are willing to wait for an API response')


class ApiIntegrationContract(ApiIntegrationContractCapsMixin,
                             ContractSuppressionMixin, ContractGeosMixin,
                             Contract):
    contract = models.OneToOneField(ApiIntegration, on_delete=models.CASCADE)

    def is_vendable(self):
        pass
