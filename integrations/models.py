from django.db import models

from buyers.mixins import ContractSuppressionMixin, ContractGeosMixin
from contracts.mixins import ContractFormMixin
from contracts.models import Contract
from integrations.controllers.leadhoop import constants as leadhoop_constants
from integrations import mixins as integration_mixins
from neutron.mixins import TimestampMixin


class ApiIntegrationContract(integration_mixins.ApiIntegrationContractCapsMixin,
                             integration_mixins.ApiIntegrationContractChannelMixin,
                             ContractFormMixin, ContractSuppressionMixin,
                             ContractGeosMixin, Contract):
    order = models.PositiveIntegerField()

    def __str__(self):
        return 'API Contract - {}'.format(self.name)

    def is_vendable(self, data, partner_contract):
        # todo is_active? - also for other is_vendable checks?
        #  do we also need data? could do more validation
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

    def __str__(self):
        return '{} - {}'.format(self.__class__.__name__, self.name)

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
    form = models.CharField(max_length=255, editable=False, default='LeadHoopSearchForm')
    version = models.CharField(max_length=10, choices=leadhoop_constants.LEADHOOP_API_VERSIONS,
                               default=leadhoop_constants.LEADHOOP_API_V2)


class IntegrationSearch(TimestampMixin, models.Model):
    integration = models.ForeignKey(ApiIntegration,
                                    related_name='searches',
                                    on_delete=models.CASCADE)
    parent = models.ForeignKey('search.ParentSearch',
                               related_name='integration_searches',
                               on_delete=models.PROTECT)
    converted_params = models.JSONField()
    status_code = models.PositiveSmallIntegerField()
    raw_response = models.CharField(max_length=10000)
    request_body = models.JSONField()
    request_headers = models.JSONField()
    parsed_response = models.JSONField(null=True, blank=True)
    has_results = models.BooleanField(default=False)
    successful = models.BooleanField(default=False)
