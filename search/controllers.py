import calendar
import copy
from elasticsearch_dsl import MultiSearch, Search, Range

from django.db.models import Q
from datetime import datetime, timedelta, time
from calendar import monthrange
import pytz

# Elastic Imports
from buyers.documents import BuyerContractDocument
from caps.documents import MonthCapDocument
from contracts.documents import ContractRelationDocument
from leads.documents import LeadDocument
from partners.documents import ChannelDocument

from buyers import constants as buyer_constants
from buyers.models import BuyerContract, Offer, OfferContract
from contracts import constants as contract_constants
from contracts.models import ContractRelation
from integrations.controllers.search_aggregator import SearchAggregator
from integrations import constants as integration_constants
from integrations.models import ApiIntegrationContract, IntegrationSearch
from leads.models import Lead
from products.constants import typeform_constants
from search.api import serializers as search_serializers
from search.models import InternalSearch, ParentSearch

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
# from integrations.controllers.leadhoop.controller import LeadHoopController
from integrations.models import LeadHoopIntegrationSearch, LeadCurrentIntegrationSearch


class SearchController:
    def __init__(self, vertical_form, use_db=False):
        self.vertical_form = vertical_form
        self.use_db = use_db
        self.parent_search = None
        self.internal_search = None
        self.internal_offers = None

    def search(self):
        self.parent_search = self.create_parent_search()
        parent_search_id = self.parent_search.pk
        if self.use_db:
            sift_controller = SiftController(self.vertical_form)
            vendable_offer_contracts = sift_controller.sift_contracts()
            self.internal_offers, product_exceptions = self.find_offers(
                vertical_form_data=self.vertical_form.cleaned_data,
                offer_contracts=vendable_offer_contracts)
            exceptions = {
                'buyer_contract': [],
                'offer_contract': [],
                'product': product_exceptions
            }
        else:
            parent_buyer_contracts = BuyerContract.objects.filter(
                parent__isnull=True, status=contract_constants.STATUS_ACTIVE)
            self.internal_offers, exceptions = self.find_internal_offers(parent_buyer_contracts)
        api_offers, api_exceptions = self.find_api_offers(self.parent_search)
        results = copy.deepcopy(integration_constants.API_STANDARDIZED_RESPONSE_TEMPLATE)
        results['id'] = parent_search_id
        results['offers'].extend(self.internal_offers)
        results['offers'].extend(api_offers)
        serializer = search_serializers.SearchAPISerializer(results, lead_data=self.vertical_form.custom_clean())
        # Need to call serializer.data BEFORE passing the serializer into self.save_internal_results
        response_data = serializer.data
        if self.internal_offers:
            self.save_internal_results(serializer)
        return response_data

    def create_parent_search(self):
        vertical_params = self.vertical_form.cleaned_data
        save_data = self.vertical_form.custom_clean()
        return ParentSearch.objects.create(
            vertical=vertical_params['vertical'],
            search_params=save_data,
            campaign=vertical_params['campaign'])

    def save_internal_results(self, serializer):
        self.internal_search = InternalSearch.objects.create(
            parent=self.parent_search,
            response=serializer.internal_offers,
            offer_hashes=serializer.offer_hashes)

    def find_internal_offers(self, parent_buyer_contracts, exit_on_exception=True):
        vertical_form_data = self.vertical_form.cleaned_data
        # Get all descendants from top level BuyerContracts
        all_possible_descendants = BuyerContract.objects.get_queryset_descendants(
            parent_buyer_contracts, include_self=True)
        filtered_possible_descendant = all_possible_descendants.filter(
            offer_contracts__isnull=False, status=contract_constants.STATUS_ACTIVE,
            vertical=vertical_form_data['vertical']).distinct()
        # Prefetch for optimization
        prefetch_descendants = filtered_possible_descendant.select_related(
            'caps', 'geo', 'form').prefetch_related('form__fields',
                                                    'geo__locations', 'caps__daycap_set', 'caps__monthcap_set',
                                                    'offer_contracts__form__fields', 'offer_contracts__offer',
                                                    'offer_contracts__geo__locations',
                                                    'offer_contracts__caps__daycap_set',
                                                    'offer_contracts__caps__monthcap_set')

        # Check if possible_vendable_buyer_contracts are vendable
        # If they are check it's offer_contracts and return offer_contracts that are vendable
        vendable_offer_contracts, buyer_exceptions, offer_contract_exceptions = self.find_vendable_offer_contracts(
            form_data=self.vertical_form.data, buyer_contracts=prefetch_descendants,
            postal_code=vertical_form_data['postal_code'],
            partner_contract=vertical_form_data['campaign'].contract,
            exit_on_exception=exit_on_exception,
        )

        # Find Vendable Offers from those vendable_offer_contracts
        vendable_offers, product_exceptions = self.find_offers(
            vertical_form_data=vertical_form_data,
            offer_contracts=vendable_offer_contracts)

        exceptions = {'buyer_contract': buyer_exceptions,
                      'offer_contract': offer_contract_exceptions,
                      'product': product_exceptions}
        return vendable_offers, exceptions

    @staticmethod
    def find_vendable_offer_contracts(form_data, buyer_contracts, postal_code, partner_contract,
                                      exit_on_exception=True):
        vendable_offer_contract_pks = []
        buyer_contract_exceptions = []
        offer_contract_exceptions = []
        # Checks if buyer_contract is vendable, if it is check if it's offer_contracts are vendable
        for buyer_contract in buyer_contracts:
            is_buyer_contract_vendable, buyer_contract_exception = buyer_contract.is_vendable(
                form_data, postal_code, partner_contract, exit_on_exception=exit_on_exception)
            if is_buyer_contract_vendable:
                for offer_contract in buyer_contract.offer_contracts.all():
                    is_offer_contract_vendable, offer_contract_exception = offer_contract.is_vendable(
                        form_data, postal_code, exit_on_exception=exit_on_exception)
                    if is_offer_contract_vendable:
                        vendable_offer_contract_pks.append(offer_contract.pk)
                    else:
                        offer_contract_exceptions.append(offer_contract_exception)
            else:
                buyer_contract_exceptions.append(buyer_contract_exception)

        return OfferContract.objects.filter(
            pk__in=vendable_offer_contract_pks), buyer_contract_exceptions, offer_contract_exceptions

    @staticmethod
    def find_offers(vertical_form_data, offer_contracts):
        vendable_offer_pks = []
        product_exceptions = []
        relevant_offers = Offer.objects.filter(contract__pk__in=offer_contracts.values_list('pk')).select_related(
            'product').prefetch_related('product__product_group',
                                        'product__educationproduct',
                                        'product__employmentproduct')
        for offer in relevant_offers:
            is_vendable, product_exception = offer.product.is_vendable(vertical_form_data)
            if is_vendable:
                vendable_offer_pks.append(offer.pk)
            else:
                product_exceptions.append(product_exception)
        return Offer.objects.filter(pk__in=vendable_offer_pks), product_exceptions

    def find_api_offers(self, parent_search=None):
        active_integration_contracts = ApiIntegrationContract.objects.filter(
            status=contract_constants.STATUS_ACTIVE,
            vertical=self.vertical_form.cleaned_data.get('vertical')).select_related(
            'caps', 'apiintegration').prefetch_related(
            'caps__daycap_set', 'caps__monthcap_set')
        vendable_integration_contract_pks = []
        vendability_exceptions = []
        for integration_contract in active_integration_contracts:
            # todo do we need source_url_exists?
            is_vendable, exceptions = integration_contract.is_vendable(
                self.vertical_form.cleaned_data, self.vertical_form.cleaned_data['campaign'].contract)
            if is_vendable:
                vendable_integration_contract_pks.append(integration_contract.pk)
            else:
                vendability_exceptions.append(exceptions)

        vendable_integration_contracts = ApiIntegrationContract.objects.filter(pk__in=vendable_integration_contract_pks)
        results = vendable_integration_contracts
        if parent_search:
            results = self.search_api_results(parent_search, vendable_integration_contracts, self.vertical_form)
        return results, vendability_exceptions

    def search_api_results(self, parent_search, vendable_contracts, vertical_form):
        form_data = vertical_form.data if isinstance(vertical_form.data, dict) else vertical_form.data.dict()
        aggregator = SearchAggregator(vendable_contracts, form_data)
        aggregator.thread_search()
        results = self.save_api_results(aggregator, parent_search)
        return results

    @staticmethod
    def create_response(integration_searches):
        api_offers = []
        for search in integration_searches.filter(standardized_response__isnull=False):
            if search.standardized_response:
                api_offers.append(search.standardized_response)
        return api_offers

    def save_api_results(self, aggregator, parent_search):
        search_pks = []
        for controller in aggregator.controller_results:
            saved_search = eval(controller.api_integration.save_model).objects.create(
                integration=controller.api_integration,
                parent=parent_search,
                converted_params=controller.fields,
                status_code=controller.response.status_code if controller.response else None,
                raw_response=controller.response.content if controller.response else None,
                request_body=controller.parsed_request_body,
                request_headers=dict(controller.response.request.headers) if controller.response else None,
                parsed_response=controller.parsed_response,
                has_results=controller.has_results,
                successful=controller.successful,
                errors=controller.errors,
                data=controller.extra_data)
            saved_search.standardize_response()
            search_pks.append(saved_search.pk)
        return self.create_response(IntegrationSearch.objects.filter(pk__in=search_pks))


class SiftController:
    def __init__(self, form_data):
        self.form_data = form_data.cleaned_data
        self.email = self.form_data.get('email')
        self.postal_code = self.form_data['postal_code'].code

    def initial_sift(self):
        """
            Does initial checks on Status, Channel, Suppression, Minimum_Rpl, and SisterBrand
            Returns contracts that pass those checks
        """
        partner_contract = self.form_data['campaign'].contract

        status_check = ~Q(status=contract_constants.STATUS_ACTIVE)

        channel_check = Q(channels__partnercontract=partner_contract)
        suppression_check = Q(contract_relations__in=ContractRelation.objects.filter(
            partner_contract=partner_contract,
            suppressed=True,
        ))
        minimum_rpl_check = Q(rpl__lt=partner_contract.minimum_rpl) if partner_contract.minimum_rpl else Q()

        sister_brand_form_data = list(
            self.form_data.get('exclude_sister_brands_by_offer_id').values_list('id', flat=True)) if self.form_data.get(
            'exclude_sister_brands_by_offer_id') else []
        leads_with_offer = list(
            Lead.objects.filter(data__lead_data__email=self.email).values_list('offer__pk', flat=True))
        combined_offer_ids = sister_brand_form_data + leads_with_offer
        sister_brand_check = Q(offer_contracts__offer__pk__in=combined_offer_ids) if combined_offer_ids else Q()

        contracts_in_tree = BuyerContract.objects.filter(channel_check).get_descendants(
            include_self=True)

        sifted_contracts = contracts_in_tree.exclude(
            id__in=contracts_in_tree.filter(
                status_check | suppression_check |
                minimum_rpl_check | sister_brand_check).get_descendants(include_self=True).values_list('id', flat=True)
        )

        return sifted_contracts

    def final_sift(self, sifted_contracts):
        """
            Does final checks on Buyer Group, Geo, Caps, Form
            Returns Contracts that pass those checks
        """

        # Buyer Group Check
        buyer_groups = sifted_contracts.filter(buyer_group__isnull=False)
        if buyer_groups:
            matching_leads = Lead.objects.filter(
                offer__contract__parent__in=buyer_groups,
                data__lead_data__email=self.email,
                sold_at__gte=datetime.now(tz=pytz.UTC) - timedelta(days=buyer_constants.BUYER_GROUP_DAYS)
            ).values_list('offer__contract__parent_id', flat=True)
            # Grab all descendants of Contracts whos id matches a lead
            buyer_group_exception_descendants = BuyerContract.objects.filter(id__in=matching_leads).get_descendants(
                include_self=True).values_list('id', flat=True)
            sifted_contracts = sifted_contracts.exclude(id__in=buyer_group_exception_descendants)

        # Geo Check
        geo_code_check = (
                Q(geo__locations__code=self.postal_code) | Q(offer_contracts__geo__locations__code=self.postal_code)
        )
        geo_sifted = sifted_contracts.filter(geo_code_check)

        # This removes descendants that don't have the geo and aren't inheriting
        geo_descendants = geo_sifted.get_descendants().filter(inherit_geos=False).exclude(geo_code_check)
        if geo_descendants:
            inherit_off_no_geo_descendants = geo_descendants.get_descendants(include_self=True).exclude(
                geo_code_check).values_list('id', flat=True)
            sifted_contracts = sifted_contracts.exclude(id__in=inherit_off_no_geo_descendants)

        sifted_contracts = self.caps_form_check(
            sifted_contracts.select_related('caps', 'form').prefetch_related('form__fields',
                                                                             'caps__daycap_set', 'caps__monthcap_set'))

        return sifted_contracts

    def sift_offer_contracts(self, buyer_ids):
        geo_code_check = (
                Q(geo__locations__code=self.postal_code) |
                Q(inherit_geos=True)
        )

        offer_contracts = OfferContract.objects.filter(geo_code_check, parent__in=buyer_ids)

        offer_contracts = self.caps_form_check(
            offer_contracts.select_related('caps', 'form').prefetch_related('form__fields',
                                                                            'caps__daycap_set', 'caps__monthcap_set'))

        return offer_contracts

    def sift_contracts(self):
        vendable_offer_contracts = None
        initial_buyer_contracts = self.initial_sift()

        if not initial_buyer_contracts:
            return [], []

        vendable_buyer_contracts = self.final_sift(initial_buyer_contracts)

        if vendable_buyer_contracts:
            vendable_offer_contracts = self.sift_offer_contracts(vendable_buyer_contracts)

        return vendable_offer_contracts

    def caps_form_check(self, contracts):
        """
            Checks caps and form on a list of contracts
        """
        capped_contracts = []
        for contract in contracts:
            contract_is_capped, capped_exceptions = contract.is_capped()
            is_form_valid, forms_exceptions = contract.search_form_is_valid(
                self.form_data, check_ancestors=False)
            if contract_is_capped or not is_form_valid:
                capped_contracts.append(contract.id)
        return contracts.exclude(id__in=capped_contracts)


class ElasticSearchController:
    def __init__(self, form):
        self.form = form.cleaned_data
        self.partner_contract = self.form['campaign'].contract
        self.buyer_document = BuyerContractDocument()
        self.date = datetime.now()
        self.buyer_contracts = []

    def search(self):

        # Database channel and rpl check takes 00.955403, this takes 00.030126
        self.buyer_contracts = self.channel_rpl_vendable()
        # Normal Suppression check takes 01.043948, this took 00.004561
        self.suppressed_vendable()
        # Normal is_capped check takes 01.455497, this took 00.030257
        self.caps_vendable()

    def channel_rpl_vendable(self):
        # get all contracts that have a channel with this partner
        channel_search = ChannelDocument.search().filter("match", partnercontract_set__id=self.partner_contract.id)
        contracts_in_channel = []
        for hit in channel_search:
            for contract in hit.buyercontract_set:
                # minimum_rpl vendability check
                if self.partner_contract.minimum_rpl:
                    if contract.rpl >= self.partner_contract.minimum_rpl:
                        contracts_in_channel.append(contract['id'])
                else:
                    contracts_in_channel.append(contract['id'])
        possible_buyers = self.buyer_document.search().filter('terms', id=contracts_in_channel).execute().hits
        descendants = self.buyer_document.get_descendants(possible_buyers)
        return descendants

    def suppressed_vendable(self):
        query = self.buyer_document.build_query(contracts=self.buyer_contracts,
                                                extra_fields={'partner_contract__id': self.partner_contract.id,
                                                              'suppressed': True},
                                                path='buyer_contract__id')
        suppressed_search = ContractRelationDocument.search().query(query).source(
            {'includes': ['buyer_contract.id']}).execute()

        suppressed_contracts = [hit['buyer_contract']['id'] for hit in suppressed_search]
        suppressed_filter = [contract for contract in self.buyer_contracts if contract['id'] in suppressed_contracts]

        self.buyer_contracts = self.buyer_document.filter_descendants(self.buyer_contracts, suppressed_filter)

    def caps_vendable(self):
        month_lead_search, day_lead_search, month_cap_search, day_cap_search = self.build_caps_multi_search()

        capped_contracts = self.capped_month_or_day(month_cap_search, month_lead_search)
        capped_contracts.extend(self.capped_month_or_day(day_cap_search, day_lead_search))

        self.buyer_contracts = self.buyer_document.filter_descendants(self.buyer_contracts, capped_contracts)

    def capped_month_or_day(self, cap_multi_search, lead_multi_search):
        capped_contracts = []
        responses = cap_multi_search.execute()
        for index, response in enumerate(responses):
            if response.hits:
                month_limit = response.hits[0].limit
                leads_sold = lead_multi_search[index].count()
                if leads_sold >= month_limit:
                    capped_contracts.append(self.buyer_contracts[index])
        return capped_contracts

    def build_caps_multi_search(self):
        month_start = datetime(day=1, month=self.date.month, year=self.date.year)
        month_end = datetime(day=calendar.monthrange(self.date.year, self.date.month)[1], month=self.date.month,
                             year=self.date.year)
        day_start = datetime.combine(self.date, time.min)  # datetime.datetime(2021, 11, 5, 0, 0)
        day_end = datetime.combine(self.date, time.max)

        month_filter = {"gte": month_start, "lte": month_end}
        day_filter = {"gte": day_start, "lte": day_end}

        ml_multi_search = MultiSearch(index='leads')
        dl_multi_search = MultiSearch(index='leads')
        mc_multi_search = MultiSearch(index='month_caps')
        dc_multi_search = MultiSearch(index='day_caps')

        for contract in self.buyer_contracts:
            offer_id_query = contract.get_offers_query()
            ml_multi_search = ml_multi_search.add(
                LeadDocument.search().query(offer_id_query).query("range", sold_at=month_filter))
            dl_multi_search = dl_multi_search.add(
                LeadDocument.search().query(offer_id_query).query("range", sold_at=day_filter))
            mc_multi_search = mc_multi_search.add(
                Search().query('match', parent__id=contract.caps).query("range", date=month_filter))
            dc_multi_search = dc_multi_search.add(
                Search().query('match', parent__id=contract.caps).query("range", date=day_filter))
        return ml_multi_search, dl_multi_search, mc_multi_search, dc_multi_search


class TypeFormMappingController:
    def __init__(self, data):
        self.data = data
        self.mapped_data = {}
        self.errors = []

    def map_fields(self):
        self.map_hidden_fields()
        self.map_standard_answers()
        self.format_postal()

    def map_standard_answers(self):
        answers = self.data.get('form_response', {}).get('answers', {})
        for answer in answers:
            answer_type = answer.get('type')
            field_ref = answer.get('field', {}).get('ref')
            internal_mapping = typeform_constants.TYPEFORM_QUESTION_MAPPING.get(field_ref) or field_ref
            if internal_mapping:
                if answer_type == 'text':
                    mapped_field = answer.get('text')
                elif answer_type == 'choices':
                    choices = answer.get('choices', {}).get('labels')
                    mapped_field = self.map_choices_field(choices, internal_mapping)
                elif answer_type == 'choice':
                    choice = answer.get('choice', {}).get('label')
                    mapped_field = self.map_choice_field(choice, internal_mapping)
                elif answer_type == 'email':
                    mapped_field = answer.get('email')
                elif answer_type == 'phone_number':
                    phone = answer.get('phone_number')
                    mapped_field = self.format_phone(phone)
                elif answer_type == 'number':
                    mapped_field = answer.get('number')
                elif answer_type == 'boolean':
                    mapped_field = answer.get('boolean')
                else:
                    self.errors.append({'answer_field_type', 'unexpected answer type'})
                    return {}

                self.mapped_data[internal_mapping] = mapped_field

    def map_choice_field(self, choice, field_ref):
        if field_ref == 'state':
            return choice
        return typeform_constants.CHOICE_FIELD_MAPPINGS.get(field_ref, {}).get(choice)

    def map_choices_field(self, choices, field_ref):
        fields = []
        for choice in choices:
            fields.append(self.map_choice_field(choice, field_ref))
        return fields

    def map_hidden_fields(self):
        hidden_fields = self.data.get('form_response', {}).get('hidden')
        if isinstance(hidden_fields, dict):
            for key, value in hidden_fields.items():
                # work_type must be a list
                if key == 'work_type' and not isinstance(value, list):
                    value = [value]
                self.mapped_data[key] = value

    @staticmethod
    def format_phone(phone):
        # Django form only wants 10 digit phone - this returns the last 10 digits of a string
        phone_len = len(phone)
        slice_amount = phone_len - 10
        return phone[slice_amount:phone_len]

    def format_postal(self):
        postal_code = self.mapped_data.get('postal_code')
        if postal_code and not isinstance(postal_code, list):
            self.mapped_data['postal_code'] = [postal_code]
