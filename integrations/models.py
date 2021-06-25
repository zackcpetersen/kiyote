from django.db import models

from buyers.mixins import ContractSuppressionMixin, ContractGeosMixin
from contracts.mixins import ContractFormMixin
from contracts.models import Contract
from integrations.controllers.leadhoop import constants as leadhoop_constants
from integrations import mixins as integration_mixins
from neutron.mixins import TimestampMixin
from neutron.utils import hash_obj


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

    def save(self, *args, **kwargs):
        if not self.controller or not self.form or not self.save_model:
            raise NotImplementedError('All subclasses must define a controller, form, and '
                                      'save_model - see LeadHoopApiIntegration for details')
        super(ApiIntegration, self).save(*args, **kwargs)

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
    save_model = models.CharField(max_length=255, editable=False, default='LeadHoopIntegrationSearch')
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
    standardized_response = models.JSONField(null=True, blank=True)
    has_results = models.BooleanField(default=False)
    successful = models.BooleanField(default=False)
    offer_hashes = models.JSONField(null=True, blank=True)

    @property
    def get_search_integration_type(self):
        if hasattr(self, 'leadhoopintegrationsearch'):
            return self.leadhoopintegrationsearch
        return NotImplementedError('You must use one of the subclassed IntegrationSearch models')

    def standardize_response(self):
        """
        Take parsed_response and turn it into a standardized response
        See SearchAPISerializer for details on standardized format
        """
        raise NotImplementedError('All subclasses must override the `standardize_response()` method')


class LeadHoopIntegrationSearch(IntegrationSearch):
    def standardize_response(self):
        # TODO leaving the commented out parts for now in case we need them later
        if self.has_results:
            results = {'id': self.parsed_response.get('search').get('id'),
                       'offers': []}
            for offer in self.parsed_response.get('search').get('offers'):
                offer_dict = {
                    'id': offer.get('id'),
                    'name': offer.get('name'),
                    'short_description': offer.get('short_description'),
                    # 'logo': offer.get('logo_url'),
                    # 'offer_type': offer.get('offer_type'),
                    # 'payout': offer.get('payout'),
                    # 'warm_transfer': offer.get('is_warm_transfer'),
                    'product_groups': [],
                    'custom_questions': []
                }
                for campus in offer.get('campuses'):
                    product_group_dict = {
                        'id': campus.get('id'),
                        'name': campus.get('name'),
                        # 'school_type': campus.get('school_type'),
                        'products': []
                    }
                    for program in campus.get('programs'):
                        product_pre_hash = '{}{}'.format(program.get('id'), offer.get('id'))
                        product_group_dict['products'].append({
                            'id': program.get('id'),
                            'name': program.get('name'),
                            'short_description': program.get('degree_name'),
                            'offer_hash': hash_obj(product_pre_hash)
                        })
                    offer_dict['product_groups'].append(product_group_dict)
                for field in offer.get('form_fields'):
                    field_dict = {
                        'id': field.get('id'),
                        'label': field.get('label_text'),
                        'name': field.get('name'),
                        # 'type': field.get('form_field_type_name'),
                        'mapping': field.get('post_key'),
                        # 'override_id': field.get('element_id'),
                        'order': field.get('sequence'),
                        'value': field.get('prefilled_value'),
                        'required': field.get('required'),
                        'options': []
                    }
                    for option in field.get('form_list_items'):
                        field_dict['options'].append({
                            'label': option.get('display'),
                            'value': option.get('value')
                        })
                    offer_dict['custom_questions'].append(field_dict)
                results['offers'].append(offer_dict)

            self.standardized_response = results
            self.save()
