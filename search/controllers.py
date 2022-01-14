import copy

from django.db.models import Q
from buyers import constants as buyer_constants
from datetime import datetime, timedelta
import pytz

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
            self.internal_offers, exceptions = self.sift_contracts()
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

    def sift_contract_tree(self, tree_id, form_data):
        partner_contract = form_data['campaign'].contract
        postal_code = form_data['postal_code'].code
        email = form_data.get('email')
        # This method checks each contract tree individually
        # Goes through standard vendability checks but in a queryset way instead of individually

        # Active Check - Not Part of Vendability but needed
        status_check = ~Q(status=contract_constants.STATUS_ACTIVE)

        # 1. Channel Vendable
        channel_check = Q(channels__partnercontract=partner_contract)

        # 2. Suppression Vendable
        suppression_check = Q(contract_relations__in=ContractRelation.objects.filter(
            partner_contract=partner_contract,
            suppressed=True,
        ))

        # 3. Minimum Rpl Vendable
        minimum_rpl_check = Q(rpl__lt=partner_contract.minimum_rpl) if partner_contract.minimum_rpl else Q()

        # 4. Sister Brand Vendable
        sister_brand_form_data = list(
            form_data.get('exclude_sister_brands_by_offer_id').values_list('id', flat=True)) if form_data.get(
            'exclude_sister_brands_by_offer_id') else []
        leads_with_offer = list(Lead.objects.filter(data__lead_data__email=email).values_list('offer__pk', flat=True))
        combined_offer_ids = sister_brand_form_data + leads_with_offer
        sister_brand_check = Q(offer_contracts__offer__pk__in=combined_offer_ids) if combined_offer_ids else Q()

        contracts_in_tree = BuyerContract.objects.filter(channel_check, tree_id=tree_id).get_descendants(
            include_self=True)

        sifted_contracts = contracts_in_tree.exclude(
            id__in=contracts_in_tree.filter(
                status_check | suppression_check |
                minimum_rpl_check | sister_brand_check).get_descendants(include_self=True).values_list('id', flat=True)
        )
        # Midpoint check, if there are none at this point then no reason to continue.
        if not sifted_contracts:
            return []

        # 5. Buyer Group Dupe Vendable
        tree_buyer_groups = sifted_contracts.filter(buyer_group__isnull=False)
        if tree_buyer_groups:
            matching_leads = Lead.objects.filter(
                offer__contract__parent__in=tree_buyer_groups,
                data__lead_data__email=email,
                sold_at__gte=datetime.now(tz=pytz.UTC) - timedelta(days=buyer_constants.BUYER_GROUP_DAYS)
            ).values_list('offer__contract__parent_id', flat=True)
            # Grab all descendants of Contracts whos id matches a lead
            buyer_group_exception_descendants = BuyerContract.objects.filter(id__in=matching_leads).get_descendants(
                include_self=True).values_list('id', flat=True)
            sifted_contracts = sifted_contracts.exclude(id__in=buyer_group_exception_descendants)

        # 6. Geo Checks
        geo_code_check = (
                Q(geo__locations__code=postal_code) | Q(offer_contracts__geo__locations__code=postal_code)
        )
        # Contracts that have the geo
        geo_sifted = sifted_contracts.filter(geo_code_check)

        # Descendants not inheriting that don't have the geo
        geo_descendants = geo_sifted.get_descendants().filter(inherit_geos=False).exclude(geo_code_check)
        if geo_descendants:
            inherit_off_no_geo_descendants = geo_descendants.get_descendants(include_self=True).exclude(
                geo_code_check).values_list('id', flat=True)
            sifted_contracts = sifted_contracts.exclude(id__in=inherit_off_no_geo_descendants)

        # 7. Caps/Form Check
        # Same check that's done in vendability check individually for now
        for index, contract in enumerate(sifted_contracts):
            contract_is_capped, capped_exceptions = contract.is_capped()
            is_form_valid, forms_exceptions = contract.search_form_is_valid(
                form_data, check_ancestors=False)
            if contract_is_capped or not is_form_valid:
                sifted_contracts.pop(index)

        return sifted_contracts.values_list('id', flat=True)

    def sift_offer_contracts(self, buyer_ids, form_data):
        postal_code = form_data['postal_code'].code

        geo_code_check = (
                Q(geo__locations__code=postal_code) |
                Q(inherit_geos=True)
        )

        offer_contracts = OfferContract.objects.filter(geo_code_check, parent__in=buyer_ids)
        # Caps/Form Check for Offer Contracts
        for index, contract in enumerate(offer_contracts):
            offer_is_capped, offer_capped_exceptions = contract.is_capped()
            is_form_valid, forms_exceptions = contract.search_form_is_valid(
                form_data, check_ancestors=False)
            if offer_is_capped or not is_form_valid:
                offer_contracts.pop(index)

        return offer_contracts

    def sift_contracts(self):

        all_buyer_trees = BuyerContract.objects.filter().order_by('tree_id').values_list('tree_id',
                                                                                         flat=True).distinct()
        vendable_buyer_contracts = []
        vendable_offer_contracts = None
        # Bulk Queries each contract tree to check vendability
        for tree_id in all_buyer_trees:
            vendable_buyer_contracts.extend(self.sift_contract_tree(tree_id, self.vertical_form.cleaned_data))

        if vendable_buyer_contracts:
            vendable_offer_contracts = self.sift_offer_contracts(vendable_buyer_contracts,
                                                                 self.vertical_form.cleaned_data)

        if vendable_offer_contracts:
            vendable_offers, product_exceptions = self.find_offers(vertical_form_data=self.vertical_form.cleaned_data,
                                                                   offer_contracts=vendable_offer_contracts)
            exceptions = {
                'buyer_contract': [],
                'offer_contract': [],
                'product': product_exceptions
            }
            return vendable_offers, exceptions

        return [], []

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
