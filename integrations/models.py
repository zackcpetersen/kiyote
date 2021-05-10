from django.db import models

from buyers.mixins import ContractSuppressionMixin, ContractGeosMixin
from contracts.models import Contract
from integrations import mixins as integration_mixins
from neutron import constants as neutron_constants
from neutron.mixins import TimestampMixin


class ApiIntegrationContract(integration_mixins.ApiIntegrationContractCapsMixin,
                             integration_mixins.ApiIntegrationContractChannelMixin,
                             ContractSuppressionMixin, ContractGeosMixin,
                             Contract):
    order = models.PositiveIntegerField()
    vertical = models.CharField(max_length=255,
                                choices=neutron_constants.VERTICAL_CHOICES)

    def __str__(self):
        return 'API Contract - {}'.format(self.name)

    def is_vendable(self, data, partner_contract):
        # is_active? - also for other is_vendable checks?
        channel_allowed, channel_exceptions = self.check_channels(partner_contract)
        is_suppressed, suppression_exceptions = self.is_suppressed(
            partner_contract, check_ancestors=False)
        is_capped, caps_exceptions = self.is_capped(
            check_ancestors=False)

        vendability = all([channel_allowed,
                           not is_suppressed,
                           not is_capped])
        exceptions = channel_exceptions + \
            suppression_exceptions + \
            caps_exceptions
        return vendability, exceptions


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
