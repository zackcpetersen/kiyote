import copy

from rest_framework.authentication import SessionAuthentication, \
    BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views, viewsets
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer, OfferContract
from contracts import constants as contract_constants
from integrations.controllers.search_aggregator import SearchAggregator
from integrations import constants as integration_constants
from integrations.models import ApiIntegrationContract, IntegrationSearch
from search.api import serializers as search_serializers
from search.forms import SearchForm, CompleteOfferContentForm
from search.models import InternalSearch, ParentSearch

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController
from integrations.models import LeadHoopIntegrationSearch, LeadCurrentIntegrationSearch
from search.forms import SearchEducationForm


class SearchView(views.APIView):
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            vertical_form = self.get_vertical_search_form(form)
            if vertical_form.is_valid():
                parent_search = self.create_parent_search(vertical_form)
                internal_offers = self.find_internal_offers(vertical_form)
                api_offers = self.find_api_offers(vertical_form, parent_search)
                results = copy.deepcopy(integration_constants.API_STANDARDIZED_RESPONSE_TEMPLATE)
                results['id'] = parent_search.pk
                results['offers'].extend(internal_offers)
                results['offers'].extend(api_offers)
                serializer = search_serializers.SearchAPISerializer(results)
                response_data = serializer.data
                if internal_offers:
                    self.save_internal_results(parent_search, serializer)
                return Response(status=200, data=response_data)
            return Response(status=400, data=vertical_form.errors)
        return Response(status=400, data=form.errors)

    @staticmethod
    def get_vertical_search_form(form):
        vertical_form_name = contract_constants.VERTICAL_SEARCH_FORMS.get(form.cleaned_data['vertical'].name)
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

    def find_internal_offers(self, vertical_form):
        vertical_form_data = vertical_form.cleaned_data
        vendable_buyer_contracts = self.find_buyer_contracts(
            form_data=vertical_form_data)

        vendable_offer_contracts = self.find_offer_contracts(
            vertical_form_data=vertical_form_data,
            buyer_contracts=vendable_buyer_contracts)

        vendable_offers = self.find_offers(
            vertical_form_data=vertical_form_data,
            offer_contracts=vendable_offer_contracts)
        return vendable_offers

    def find_api_offers(self, vertical_form, parent_search):
        active_integration_contracts = ApiIntegrationContract.objects.filter(status=contract_constants.STATUS_ACTIVE)
        vendable_integration_contract_pks = []
        vendability_exceptions = []
        for integration_contract in active_integration_contracts:
            # todo do we need source_url_exists?
            is_vendable, exceptions = integration_contract.is_vendable(
                vertical_form.cleaned_data, vertical_form.cleaned_data['campaign'].contract)
            if is_vendable:
                vendable_integration_contract_pks.append(integration_contract.pk)
            else:
                vendability_exceptions.extend(exceptions)

        if vendability_exceptions:
            self.save_vendability_exceptions(parent_search, vendability_exceptions)
        vendable_integration_contracts = ApiIntegrationContract.objects.filter(pk__in=vendable_integration_contract_pks)
        aggregator = SearchAggregator(vendable_integration_contracts, vertical_form.data.dict())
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
                status_code=controller.response.status_code,
                raw_response=controller.response.content,
                request_body=controller.parsed_request_body,
                request_headers=dict(controller.response.request.headers),
                parsed_response=controller.parsed_response,
                has_results=controller.has_results,
                successful=controller.successful,
                errors=controller.errors,
                data=controller.extra_data)
            saved_search.standardize_response()
            search_pks.append(saved_search.pk)
        return self.create_response(IntegrationSearch.objects.filter(pk__in=search_pks))

    def find_buyer_contracts(self, form_data):
        vendable_buyer_contracts = BuyerContract.objects.none()
        parent_buyer_contracts = BuyerContract.objects.filter(parent__isnull=True)  # status='active'? or check in is_vendable on bc?
        return self.buyer_contract_is_vendable(
            data=form_data,
            buyer_contracts=parent_buyer_contracts,
            partner_contract=form_data['campaign'].contract,
            postal_code=form_data['postal_code'],
            vendable_buyer_contracts=vendable_buyer_contracts)

    # This function is recursive so must stay separate
    def buyer_contract_is_vendable(self, data,
                                   buyer_contracts,
                                   partner_contract, postal_code,
                                   vendable_buyer_contracts):
        for buyer_contract in buyer_contracts:
            is_vendable, exceptions = buyer_contract.is_vendable(
                data, postal_code, partner_contract)
            if is_vendable:
                if buyer_contract.offer_contracts.exists():
                    # Calling filter so that the union (|=) returns a queryset instead of single instance
                    vendable_buyer_contracts |= BuyerContract.objects.filter(pk=buyer_contract.pk)
                children = buyer_contract.get_children()
                vendable_buyer_contracts |= self.buyer_contract_is_vendable(
                    data, children, partner_contract, postal_code,
                    vendable_buyer_contracts)
        return vendable_buyer_contracts

    @staticmethod
    def find_offer_contracts(vertical_form_data, buyer_contracts):
        vendable_offer_contracts = OfferContract.objects.none()
        for buyer_contract in buyer_contracts:
            for offer_contract in buyer_contract.offer_contracts.all():
                is_vendable, exceptions = offer_contract.is_vendable(
                    vertical_form_data, vertical_form_data['postal_code'],
                    vertical_form_data['campaign'].contract)
                if is_vendable:
                    if offer_contract.offer:
                        vendable_offer_contracts |= OfferContract.objects.filter(pk=offer_contract.pk)
        return vendable_offer_contracts

    @staticmethod
    def find_offers(vertical_form_data, offer_contracts):
        vendable_offers = Offer.objects.none()
        relevant_offers = Offer.objects.filter(contract__pk__in=offer_contracts.values_list('pk'),
                                               contract__parent__vertical=vertical_form_data['vertical'])
        for offer in relevant_offers:
            is_vendable, exceptions = offer.product.is_vendable(vertical_form_data)
            if is_vendable:
                vendable_offers |= Offer.objects.filter(pk=offer.pk)
        return vendable_offers

    @staticmethod
    def save_vendability_exceptions(parent_search, exceptions):
        parent_search.integration_search_exceptions = str(exceptions)
        parent_search.save()


class CompleteOfferContent(views.APIView):
    def get(self, request):
        form = CompleteOfferContentForm(data=request.GET)
        if form.is_valid():
            offer_id = form.cleaned_data.get('offer_id')
            offer = Offer.objects.select_related(
                'contract__caps', 'contract__form', 'contract__parent',
                'product__educationproduct', 'product__product_group__brand',
                'product__product_group__campus'
            ).get(pk=offer_id)
            if offer:
                serializer = search_serializers.CompleteOfferContentSerializer(offer)
                return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ParentSearchViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = ParentSearch.objects.all()
    serializer_class = search_serializers.ParentSearchSerializer


class InternalSearchViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = InternalSearch.objects.all()
    serializer_class = search_serializers.InternalSearchSerializer
