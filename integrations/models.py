from decimal import Decimal, InvalidOperation

from django.db import models

from buyers.mixins import ContractSuppressionMixin, ContractGeosMixin
from contracts.mixins import ContractDeliveriesMixin, ContractFormMixin
from contracts.models import Contract
from integrations import constants as integration_constants
from integrations.controllers.serializers import SearchStandardizedResultSerializer
from integrations.controllers.leadhoop import constants as leadhoop_constants
from integrations import mixins as integration_mixins
from neutron.mixins import TimestampMixin
from neutron.utils import hash_obj
from search import response_controllers

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadcurrent.controller import LeadCurrentController
from integrations.controllers.leadhoop.controller import LeadHoopController


class ApiIntegrationContract(integration_mixins.ApiIntegrationContractCapsMixin,
                             integration_mixins.ApiIntegrationContractChannelMixin,
                             integration_mixins.ApiIntegrationFormValidMixin,
                             ContractDeliveriesMixin, ContractFormMixin,
                             ContractSuppressionMixin, Contract):
    order = models.PositiveIntegerField()
    revenue_method = models.ForeignKey('deliveries.IntegrationDelivery', null=True,
                                       blank=True, on_delete=models.SET_NULL)
    rpl = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)

    def is_vendable(self, data, partner_contract):
        channel_allowed, channel_exceptions = self.check_channels(partner_contract)
        is_suppressed, suppression_exceptions = self.is_suppressed(
            partner_contract, check_ancestors=False)
        is_capped, caps_exceptions = self.is_capped(
            check_ancestors=False)
        form_valid, form_exceptions = self.integration_form_is_valid(data)
        custom_form_valid, custom_form_exceptions = self.integration_custom_form_is_valid(data)

        vendability = all([channel_allowed,
                           form_valid,
                           custom_form_valid,
                           not is_suppressed,
                           not is_capped])
        exceptions = channel_exceptions + \
            form_exceptions + \
            custom_form_exceptions + \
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
        if not hasattr(self, 'controller') or not hasattr(self, 'form') or not hasattr(self, 'save_model'):
            raise NotImplementedError('All subclasses must define a controller, form, and '
                                      'save_model - see LeadHoopApiIntegration for details')
        if not self.timeout:
            self.timeout = 10
        super(ApiIntegration, self).save(*args, **kwargs)

    def __str__(self):
        return '{} - {}'.format(self.__class__.__name__, self.name)

    @property
    def integration_type(self):
        if hasattr(self, 'leadhoopapiintegration'):
            return self.leadhoopapiintegration
        if hasattr(self, 'leadcurrentapiintegration'):
            return self.leadcurrentapiintegration

    def prepare_delivery(self, lead, lead_data, external_search):
        """
        Override to format lead data or pre-ping
        """
        return lead_data


class LeadHoopApiIntegration(ApiIntegration):
    api_partner_code = models.CharField(max_length=255)
    api_username = models.CharField(max_length=255)
    api_password = models.CharField(max_length=255)
    version = models.CharField(max_length=10, choices=leadhoop_constants.LEADHOOP_API_VERSIONS,
                               default=leadhoop_constants.LEADHOOP_API_V2)
    controller = models.CharField(max_length=255, editable=False,
                                  default='LeadHoopController')
    form = models.CharField(max_length=255, editable=False, default='LeadHoopSearchForm')
    save_model = models.CharField(max_length=255, editable=False, default='LeadHoopIntegrationSearch')


class LeadCurrentApiIntegration(ApiIntegration):
    access_key = models.CharField(max_length=255)
    api_headers = models.JSONField(default=dict)
    results_url = models.URLField(default='https://leadcurrentcrm.com/onesearch/xapiv3/results/')
    transfers_url = models.URLField(default='https://leadcurrentcrm.com/onesearch/xapiv3/transfers/')
    ping_url = models.URLField(default='https://leadcurrentcrm.com/onesearch/xapiv3/ping/')
    controller = models.CharField(max_length=255, editable=False,
                                  default='LeadCurrentController')
    form = models.CharField(max_length=255, editable=False, default='LeadCurrentSearchForm')
    save_model = models.CharField(max_length=255, editable=False, default='LeadCurrentIntegrationSearch')

    def save(self, *args, **kwargs):
        if not self.api_headers:
            self.api_headers = {"Accept": "application/json",
                                "Content-Type": "application/json-patch+json"}
        super(LeadCurrentApiIntegration, self).save(*args, **kwargs)

    def prepare_delivery(self, lead, lead_data, external_search):
        controller = eval(self.controller)(search=False, integration=self, fields=lead_data)
        lead.data['ping_response'] = controller.extra_data
        lead.save()
        if controller.errors:
            external_search.errors['submit_errors'] = controller.errors
            external_search.save()
        return controller.fields


class IntegrationSearch(TimestampMixin, models.Model):
    integration = models.ForeignKey(ApiIntegration,
                                    related_name='searches',
                                    on_delete=models.CASCADE)
    parent = models.ForeignKey('search.ParentSearch',
                               related_name='integration_searches',
                               on_delete=models.PROTECT)
    lead = models.OneToOneField('leads.Lead', blank=True, null=True,
                                related_name='integration_search',
                                on_delete=models.SET_NULL)
    converted_params = models.JSONField(blank=True, null=True)
    status_code = models.PositiveSmallIntegerField(blank=True, null=True)
    raw_response = models.CharField(max_length=10000, blank=True, null=True)
    request_body = models.JSONField(blank=True, null=True)
    request_headers = models.JSONField(blank=True, null=True)
    parsed_response = models.JSONField(blank=True, null=True)
    standardized_response = models.JSONField(blank=True, null=True)
    has_results = models.BooleanField(default=False)
    successful = models.BooleanField(default=False)
    offer_hashes = models.JSONField(blank=True, null=True)
    errors = models.JSONField(blank=True, null=True)
    data = models.JSONField(default=dict)

    # TODO this should probably be abstract
    # class Meta:
    #     abstract = True

    @property
    def get_search_integration_type(self):
        if hasattr(self, 'leadhoopintegrationsearch'):
            return self.leadhoopintegrationsearch
        elif hasattr(self, 'leadcurrentintegrationsearch'):
            return self.leadcurrentintegrationsearch
        return NotImplementedError('You must use one of the subclassed IntegrationSearch models')

    def standardize_response(self):
        """
        Take parsed_response and turn it into a standardized response
        See SearchResultController for details on standardized format
        """
        raise NotImplementedError('All subclasses must override the `standardize_response()` method')

    def hash_product(self, *args):
        raise NotImplementedError('Each subclassed IntegrationSearch must have a `hash_product()` method')

    def add_hash_dict(self, *args):
        raise NotImplementedError('Each subclassed IntegrationSearch must have a `add_hash_dict()` method')

    def add_payout(self, hashed_product, payout):
        self.data[integration_constants.PAYOUT_FORMATTING_STRING.format(
            hashed_product)] = str(payout)
        self.save()

    def get_payout(self, offer_hash):
        payout_str = integration_constants.PAYOUT_FORMATTING_STRING.format(offer_hash)
        payout = self.data.get(payout_str)
        try:
            return Decimal(payout)
        except (TypeError, InvalidOperation):
            return Decimal(0.00)


class LeadCurrentIntegrationSearch(IntegrationSearch):
    def standardize_response(self):
        if self.has_results:
            results = response_controllers.SearchResultController()
            for offer in self.parsed_response:
                offer_controller = response_controllers.SearchOfferController(
                    offer_id=offer.get('result_identifier'),
                    name=offer.get('brand_name'),
                    logos=offer.get('logo'))
                if offer_controller.name not in [offer.name for offer in results.offers]:
                    results.offers.append(offer_controller)
                else:
                    # set offer_controller to already existing one that matches name
                    for existing_offer in results.offers:
                        if offer_controller.name == existing_offer.name:
                            offer_controller = existing_offer
                            break

                product_group_controller = response_controllers.SearchProductGroupController(
                    id=offer.get('schoolid'),
                    name=offer.get('school'),
                    is_online=offer.get('online'))
                if product_group_controller.id not in [product_group.id for offer in
                                                       results.offers for product_group in offer.product_groups]:
                    offer_controller.product_groups.append(product_group_controller)
                else:
                    # set product_group_controller to already existing one that matches id
                    for existing_offer in results.offers:
                        for existing_product_group in existing_offer.product_groups:
                            if product_group_controller.id == existing_product_group.id:
                                product_group_controller = existing_product_group
                                break

                hidden_custom_questions = [question for question in offer.get('questions')
                                           if question.get('QuestionType') == 'HiddenField'
                                           and 'tcpa' not in question.get('QuestionFieldName')]
                hashed_product, hash_dict = self.hash_product(
                    self.integration.integration_type.access_key,
                    self.data.get('search_response').get('search_identifier'),
                    offer.get('result_identifier'),
                    offer.get('result_set_identifier'),
                    hidden_custom_questions)
                results.offer_hashes.update(hash_dict)

                # adding payout to self.data - used in `get_payout()` above
                self.add_payout(hashed_product, offer.get('payout'))

                product_controller = response_controllers.SearchEducationProductController(
                    name=offer.get('program'),
                    product_id=offer.get('result_identifier'),
                    offer_hash=hashed_product)
                product_group_controller.products.append(product_controller)

                order = 0
                for question in offer.get('questions'):
                    tcpa_or_not_hidden = not question.get(
                        'QuestionType') == 'HiddenField' or 'tcpa_consent' in question.get('QuestionFieldName')
                    duplicate_question = question.get('QuestionFieldName') in [question.mapping for question in
                                                                               offer_controller.custom_questions]
                    if tcpa_or_not_hidden and not duplicate_question:
                        custom_question_controller = response_controllers.SearchCustomQuestionController(
                            field_type=question.get('QuestionType'),
                            mapping=question.get('QuestionFieldName'),
                            label=question.get('QuestionDescription'),
                            order=order,
                            required=question.get('QuestionRequired'),
                            value=question.get('QuestionValue'))
                        if question.get('QuestionOptions'):
                            for option in question.get('QuestionOptions'):
                                option_controller = response_controllers.SearchCustomQuestionOptionController(
                                    label=option.get('OptionLabel'),
                                    value=option.get('OptionValue'))
                                custom_question_controller.options.append(option_controller)
                        offer_controller.custom_questions.append(custom_question_controller)
                        order += 1

            serializer = SearchStandardizedResultSerializer(results)
            self.standardized_response = serializer.data
            self.offer_hashes = results.offer_hashes
            self.save()

    def hash_product(self, access_key, search_id, search_result_id,
                     search_result_set_id, hidden_custom_questions):
        product_pre_hash = '{}{}{}{}'.format(
            access_key, search_id, search_result_id, search_result_set_id)
        hashed_product = hash_obj(product_pre_hash)
        hash_dict = self.add_hash_dict(
            hashed_product, access_key, search_id, search_result_id,
            search_result_set_id, hidden_custom_questions)
        return hashed_product, hash_dict

    def add_hash_dict(self, hashed_product, access_key, search_id,
                      search_result_id, search_result_set_id, hidden_custom_questions):
        return {
            hashed_product: {
                'accesskey': access_key,
                'search_identifier': search_id,
                'search_result_identifier': search_result_id,
                'search_result_set_identifier': search_result_set_id,
                'answers': {question.get('QuestionFieldName'): question.get(
                    'QuestionValue') for question in hidden_custom_questions}
            }
        }


class LeadHoopIntegrationSearch(IntegrationSearch):
    def standardize_response(self):
        if self.has_results:
            results = response_controllers.SearchResultController(
                search_id=self.parsed_response.get('search').get('id'))

            for offer in self.parsed_response.get('search').get('offers'):
                offer_controller = response_controllers.SearchOfferController(
                    offer_id=offer.get('id'),
                    name=offer.get('name'),
                    short_description=offer.get('short_description'))
                results.offers.append(offer_controller)

                for product_group in offer.get('campuses'):
                    product_group_controller = response_controllers.SearchProductGroupController(
                        id=product_group.get('id'),
                        name=product_group.get('name'))
                    offer_controller.product_groups.append(product_group_controller)

                    for product in product_group.get('programs'):
                        hashed_product, hash_dict = self.hash_product(
                            results.id, offer_controller.id, product.get('id'),
                            product_group_controller.id)
                        results.offer_hashes.update(hash_dict)
                        # adding payout to self.data - used in `get_payout()` above
                        self.add_payout(hashed_product, offer.get('payout'))
                        product_controller = response_controllers.SearchEducationProductController(
                            product_id=product.get('id'),
                            name=product.get('name'),
                            short_description=product.get('degree_name'),
                            offer_hash=hashed_product)
                        product_group_controller.products.append(product_controller)

                for custom_question in offer.get('form_fields'):
                    custom_question_controller = response_controllers.SearchCustomQuestionController(
                        field_id=custom_question.get('id'),
                        field_type=custom_question.get('form_field_type_name'),
                        mapping=custom_question.get('post_key'),
                        label=custom_question.get('label_text'),
                        order=custom_question.get('sequence'),
                        required=custom_question.get('required'))
                    offer_controller.custom_questions.append(custom_question_controller)

                    if custom_question.get('form_list_items'):
                        for option in custom_question.get('form_list_items'):
                            option_controller = response_controllers.SearchCustomQuestionOptionController(
                                label=option.get('display'),
                                value=option.get('value'))
                            custom_question_controller.options.append(option_controller)

            serializer = SearchStandardizedResultSerializer(results)
            self.standardized_response = serializer.data
            self.offer_hashes = results.offer_hashes
            self.save()

    def hash_product(self, search_id, offer_id, program_id, campus_id):
        product_pre_hash = '{}{}{}{}'.format(
            search_id, offer_id, program_id, campus_id)
        hashed_product = hash_obj(product_pre_hash)
        hash_dict = self.add_hash_dict(hashed_product, search_id,
                                       offer_id, program_id, campus_id)
        return hashed_product, hash_dict

    @staticmethod
    def add_hash_dict(hashed_product, search_id, offer_id, program_id, campus_id):
        return {
            hashed_product: {
                'search_id': search_id,
                'offer_id': offer_id,
                'lead_education[program_id]': program_id,
                'lead_education[campus_id]': campus_id
            }
        }
