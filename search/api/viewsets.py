import copy

from rest_framework import views, viewsets
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from buyers.models import BuyerContract, Offer, OfferContract
from contracts import constants as contract_constants
from integrations.controllers.search_aggregator import SearchAggregator
from integrations import constants as integration_constants
from integrations.models import ApiIntegrationContract, IntegrationSearch
from search.api import serializers as search_serializers
from search.forms import CompleteOfferContentForm, SearchForm
from search.models import InternalSearch, ParentSearch

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController
from integrations.models import LeadHoopIntegrationSearch, LeadCurrentIntegrationSearch
from search.forms import EducationOfferWhyForm, EmploymentOfferWhyForm, SearchEducationForm, SearchEmploymentForm


class SearchView(views.APIView):
    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            # https://slimwiki.com/neutron-interactive/adding-a-vertical-to-protonv2
            vertical_form = self.get_vertical_form(form, contract_constants.VERTICAL_SEARCH_FORMS)
            if vertical_form.is_valid():
                parent_search = self.create_parent_search(vertical_form)
                # Get Top Level Buyer_Contracts that are active
                parent_buyer_contracts = BuyerContract.objects.filter(
                    parent__isnull=True, status=contract_constants.STATUS_ACTIVE)
                # Check Internal and Api Offers
                internal_offers, exceptions = self.find_internal_offers(vertical_form, parent_buyer_contracts)
                api_offers, api_exceptions = self.find_api_offers(vertical_form, parent_search)
                results = copy.deepcopy(integration_constants.API_STANDARDIZED_RESPONSE_TEMPLATE)
                results['id'] = parent_search.pk
                results['offers'].extend(internal_offers)
                results['offers'].extend(api_offers)
                serializer = search_serializers.SearchAPISerializer(results, lead_data=vertical_form.custom_clean())
                # Need to call serializer.data BEFORE passing the serializer into self.save_internal_results
                response_data = serializer.data
                if internal_offers:
                    self.save_internal_results(parent_search, serializer)
                return Response(status=200, data=response_data)
            return Response(status=400, data=vertical_form.errors)
        return Response(status=400, data=form.errors)

    @staticmethod
    def get_vertical_form(form, vertical_forms):
        vertical_form_name = vertical_forms.get(form.cleaned_data['vertical'].name)
        vertical_form = eval(vertical_form_name)(data=form.data)
        return vertical_form

    @staticmethod
    def create_parent_search(vertical_form):
        vertical_params = vertical_form.cleaned_data
        save_data = vertical_form.custom_clean()
        return ParentSearch.objects.create(
            vertical=vertical_params['vertical'],
            search_params=save_data,
            campaign=vertical_params['campaign'])

    @staticmethod
    def save_internal_results(parent_search, serializer):
        InternalSearch.objects.create(parent=parent_search,
                                      response=serializer.internal_offers,
                                      offer_hashes=serializer.offer_hashes)

    def find_internal_offers(self, vertical_form, parent_buyer_contracts):
        vertical_form_data = vertical_form.cleaned_data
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
            form_data=vertical_form_data, buyer_contracts=prefetch_descendants,
            postal_code=vertical_form_data['postal_code'],
            partner_contract=vertical_form_data['campaign'].contract)

        # Find Vendable Offers from those vendable_offer_contracts
        vendable_offers, product_exceptions = self.find_offers(
            vertical_form_data=vertical_form_data,
            offer_contracts=vendable_offer_contracts)

        exceptions = {'buyer_contract': buyer_exceptions,
                      'offer_contract': offer_contract_exceptions,
                      'product': product_exceptions}
        return vendable_offers, exceptions

    @staticmethod
    def find_vendable_offer_contracts(form_data, buyer_contracts, postal_code, partner_contract):
        vendable_offer_contract_pks = []
        buyer_contract_exceptions = []
        offer_contract_exceptions = []
        # Checks if buyer_contract is vendable, if it is check if it's offer_contracts are vendable
        for buyer_contract in buyer_contracts:
            is_buyer_contract_vendable, buyer_contract_exception = buyer_contract.is_vendable(
                form_data, postal_code, partner_contract)
            if is_buyer_contract_vendable:
                for offer_contract in buyer_contract.offer_contracts.all():
                    is_offer_contract_vendable, offer_contract_exception = offer_contract.is_vendable(
                        form_data, postal_code,
                        partner_contract)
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

    def find_api_offers(self, vertical_form, parent_search=None):
        active_integration_contracts = ApiIntegrationContract.objects.filter(
            status=contract_constants.STATUS_ACTIVE,
            vertical=vertical_form.cleaned_data.get('vertical')).select_related(
            'caps', 'apiintegration').prefetch_related(
            'caps__daycap_set', 'caps__monthcap_set')
        vendable_integration_contract_pks = []
        vendability_exceptions = []
        for integration_contract in active_integration_contracts:
            # todo do we need source_url_exists?
            is_vendable, exceptions = integration_contract.is_vendable(
                vertical_form.cleaned_data, vertical_form.cleaned_data['campaign'].contract)
            if is_vendable:
                vendable_integration_contract_pks.append(integration_contract.pk)
            else:
                vendability_exceptions.append(exceptions)

        vendable_integration_contracts = ApiIntegrationContract.objects.filter(pk__in=vendable_integration_contract_pks)
        results = vendable_integration_contracts
        if parent_search:
            results = self.search_api_results(parent_search, vendable_integration_contracts, vertical_form)
        return results, vendability_exceptions

    def search_api_results(self, parent_search, vendable_contracts, vertical_form):
        aggregator = SearchAggregator(vendable_contracts, vertical_form.data.dict())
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


class CompleteOfferContent(views.APIView):
    def get(self, request):
        form = CompleteOfferContentForm(data=request.GET)
        if form.is_valid():
            offer = form.cleaned_data.get('offer_id')
            serializer = search_serializers.CompleteOfferContentSerializer(offer)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ParentSearchViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = ParentSearch.objects.all()
    serializer_class = search_serializers.ParentSearchSerializer


class InternalSearchViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAdmin]

    queryset = InternalSearch.objects.all()
    serializer_class = search_serializers.InternalSearchSerializer


class OfferWhyView(SearchView):
    permission_classes = [IsAdmin]

    def get(self, request):
        form = SearchForm(request.GET)
        if form.is_valid():
            vertical_offer_why_form = self.get_vertical_form(form, contract_constants.VERTICAL_OFFER_WHY_FORMS)
            if vertical_offer_why_form.is_valid():
                internal_offers, internal_exceptions = self.offer_why_internal(vertical_offer_why_form)
                external_offers, external_exceptions = self.find_api_offers(vertical_offer_why_form)

                response = {'internal_offers': internal_offers.values('id', 'name'),
                            'internal_exceptions': self.serialize_exceptions(internal_exceptions),
                            'external_offers': external_offers.values('id', 'name'),
                            'external_exceptions': self.serialize_exceptions(external_exceptions)}
                return Response(status=200, data=response)
            return Response(status=400, data=vertical_offer_why_form.errors)
        return Response(status=400, data=form.errors)

    def offer_why_internal(self, form):
        # If specific offer_contracts are passed, only check those. Else start at the top and check everything
        check_offer_contracts = form.cleaned_data.get('offer_contracts')
        if check_offer_contracts:
            buyer_contracts = BuyerContract.objects.filter(
                offer_contracts__in=check_offer_contracts,
                status=contract_constants.STATUS_ACTIVE)
        else:
            buyer_contracts = BuyerContract.objects.filter(
                parent__isnull=True, status=contract_constants.STATUS_ACTIVE)

        internal_offers, exceptions = self.find_internal_offers(form, buyer_contracts)
        return internal_offers, exceptions

    def serialize_exceptions(self, exceptions):
        # Recursive method to serialize exceptions
        if isinstance(exceptions, list):
            return [self.serialize_exceptions(x) for x in exceptions]
        elif isinstance(exceptions, dict):
            return {self.serialize_exceptions(key): self.serialize_exceptions(val) for key, val in exceptions.items()}
        elif isinstance(exceptions, int) and not isinstance(exceptions, bool):
            return exceptions
        elif isinstance(exceptions, BaseException):
            return '{}: {}'.format(exceptions.__class__.__name__, str(exceptions))
        else:
            return str(exceptions)
