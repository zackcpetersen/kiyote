from django.db import models

from buyers.mixins import ContractSuppressionMixin, ContractGeosMixin
from contracts.models import Contract
from integrations.mixins import ApiIntegrationContractCapsMixin
from neutron import constants as neutron_constants
from neutron.mixins import TimestampMixin


class ApiIntegrationContract(ApiIntegrationContractCapsMixin,
                             ContractSuppressionMixin, ContractGeosMixin,
                             Contract):
    order = models.PositiveIntegerField()

    def is_vendable(self):
        pass


class ApiIntegration(TimestampMixin, models.Model):
    name = models.CharField(max_length=255,
                            verbose_name='Api Integration Name')
    contract = models.OneToOneField(ApiIntegrationContract, on_delete=models.CASCADE)
    timeout = models.PositiveSmallIntegerField(
        default=10,
        help_text='The longest you are willing to wait for an API to respond')
    search_url = models.URLField()
    submit_url = models.URLField()

    @property
    def api_name(self):
        if hasattr(self, 'leadhoopapiintegration'):
            return self.leadhoopapiintegration


class LeadHoopApiIntegration(ApiIntegration):
    api_partner_code = models.CharField(max_length=255)
    api_username = models.CharField(max_length=255)
    api_password = models.CharField(max_length=255)
    controller = models.CharField(max_length=255, editable=False,
                                  default='LeadHoopController')
