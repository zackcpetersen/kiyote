from django.db import models

from buyers.mixins import ContractSuppressionMixin, ContractGeosMixin
from contracts.models import Contract
from integrations.mixins import ApiIntegrationContractCapsMixin
from neutron.mixins import TimestampMixin


class ApiIntegrationContract(ApiIntegrationContractCapsMixin,
                             ContractSuppressionMixin, ContractGeosMixin,
                             Contract):
    locations_hash = models.ForeignKey('locations.LocationSetHash',
                                       null=True, blank=True,
                                       on_delete=models.PROTECT)


class ApiIntegration(TimestampMixin, models.Model):
    name = models.CharField(max_length=255,
                            verbose_name='Api Integration Name')
    contract = models.OneToOneField(ApiIntegrationContract,
                                    on_delete=models.CASCADE)
