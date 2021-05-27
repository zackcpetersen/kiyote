from rest_framework.authentication import SessionAuthentication, \
    BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views, viewsets
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer, OfferContract
from contracts import constants as contract_constants
from integrations.controllers.search_aggregator import SearchAggregator
from integrations.models import ApiIntegrationContract, IntegrationSearch
from integrations import utils as integration_utils
from partners.models import Campaign
from products.models.core_models import Brand
from search.api import serializers as search_serializers
from search.forms import SearchForm, SearchEducationForm, \
    CompleteOfferContentForm
from search.models import ParentSearch

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadhoop.controller import LeadHoopController


class SearchView(views.APIView):
    # authentication_classes = [SessionAuthentication, BasicAuthentication]
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            brands_dict = {}
            vertical_form = self.get_vertical_search_form(form)
            if vertical_form.is_valid():
                save_data = vertical_form.custom_clean()
                parent_search = self.create_parent_search_obj(save_data, vertical_form.cleaned_data)
                # internal_offers = self.find_internal_offers(form.cleaned_data, vertical_form.cleaned_data)
                external_results = self.find_api_offers(vertical_form, parent_search)

                brands_dict.update(
                    # **internal_offers,
                    **external_results)
                return Response(brands_dict)
            return Response(status=400, data=vertical_form.errors)
        return Response(status=400, data=form.errors)

    @staticmethod
    def get_vertical_search_form(form):
        vertical_form_name = contract_constants.VERTICAL_SEARCH_FORMS.get(form.cleaned_data['vertical'].name)
        vertical_form = eval(vertical_form_name)(data=form.data)
        return vertical_form

    @staticmethod
    def create_parent_search_obj(save_data, vertical_params):
        return ParentSearch.objects.create(
            vertical=vertical_params['vertical'],
            search_params=save_data,
            campaign=vertical_params['campaign'])

    def find_internal_offers(self, form_data, vertical_form_data):
        vendable_buyer_contracts = self.find_buyer_contracts(
            form_data=form_data)

        vendable_offer_contracts = self.find_offer_contracts(
            form_data=form_data,
            vertical_form_data=vertical_form_data,
            buyer_contracts=vendable_buyer_contracts)

        vendable_offers = self.find_offers(
            form_data=form_data,
            vertical_form_data=vertical_form_data,
            offer_contracts=vendable_offer_contracts)

        return self.create_results(vendable_offers,
                                   vendable_buyer_contracts,
                                   vendable_offer_contracts)

    def find_api_offers(self, vertical_form, parent_search):
        active_api_contracts = ApiIntegrationContract.objects.filter(status=contract_constants.STATUS_ACTIVE)
        vendable_api_contracts = ApiIntegrationContract.objects.none()
        for api_contract in active_api_contracts:
            is_vendable, exceptions = api_contract.is_vendable(
                vertical_form.cleaned_data, vertical_form.cleaned_data['campaign'].contract)
            if is_vendable:
                vendable_api_contracts |= ApiIntegrationContract.objects.filter(pk=api_contract.pk)

        aggregator = SearchAggregator(vendable_api_contracts, vertical_form.data.dict())
        aggregator.thread_search()
        self.save_api_results(aggregator, parent_search)
        return aggregator.external_results

    def save_api_results(self, aggregator, parent_search):
        for controller in aggregator.controller_results:
            parsed_request_body = integration_utils.parse_request_body(controller.response.request.body)
            IntegrationSearch.objects.create(
                integration=controller.api_integration,
                parent=parent_search,
                converted_params=controller.fields,
                status_code=controller.response.status_code,
                raw_response=controller.response.content,
                request_body=parsed_request_body,
                request_headers=dict(controller.response.request.headers),
                parsed_response=controller.parsed_response,
                has_results=controller.has_results,
                successful=controller.successful)

    @staticmethod
    def create_results(vendable_offers, vendable_buyer_contracts,
                       vendable_offer_contracts):
        # get vendable_brands from vendable_offers
        vendable_offer_brand_pks = set()
        for offer in vendable_offers:
            vendable_offer_brand_pks.add(
                offer.product.product_group.brand.pk)
        vendable_brands = Brand.objects.filter(
            pk__in=vendable_offer_brand_pks)

        num_brands = vendable_brands.count()
        num_offers = vendable_offers.count()

        brand_serializer = search_serializers.SearchBrandSerializer(vendable_brands, many=True)
        brands_dict = {
            "brands": brand_serializer.data,
            "num_brands": num_brands,
            "num_offers": num_offers
        }

        for brand in brands_dict.get('brands'):
            vendable_brand_buyer_contracts = vendable_buyer_contracts.filter(
                offer_contracts__offer__product__product_group__brand=brand.get(
                    'brand_id'))
            buyer_contract_serializer = search_serializers.SearchBuyerContractSerializer(
                vendable_brand_buyer_contracts, many=True)
            brand.update({'buyer_contracts': buyer_contract_serializer.data})

            for buyer_contract in brand.get('buyer_contracts'):
                vendable_buyer_offer_contracts = vendable_offer_contracts.filter(
                    parent=buyer_contract.get('contract_id'))
                offer_contract_serializer = search_serializers.SearchOfferContractSerializer(
                    vendable_buyer_offer_contracts, many=True)
                buyer_contract.update({
                    'offer_contracts': offer_contract_serializer.data})

                for offer_contract in buyer_contract.get(
                        'offer_contracts'):
                    vendable_contract_offers = vendable_offers.filter(
                        contract=offer_contract.get('contract_id'))
                    offer_serializer = search_serializers.SearchOfferSerializer(
                        vendable_contract_offers, many=True)
                    offer_contract.update(
                        {"offers": offer_serializer.data})
        return brands_dict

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
                self.buyer_contract_is_vendable(
                    data, children, partner_contract, postal_code,
                    vendable_buyer_contracts)
        return vendable_buyer_contracts.distinct()

    @staticmethod
    def find_offer_contracts(form_data, vertical_form_data, buyer_contracts):
        vendable_offer_contracts = OfferContract.objects.none()
        for buyer_contract in buyer_contracts:
            for offer_contract in buyer_contract.offer_contracts.all():
                is_vendable, exceptions = offer_contract.is_vendable(
                    vertical_form_data, form_data['postal_code'], form_data['campaign'].contract)
                if is_vendable:
                    if offer_contract.offer:
                        vendable_offer_contracts |= OfferContract.objects.filter(pk=offer_contract.pk)
        return vendable_offer_contracts.distinct()

    @staticmethod
    def find_offers(form_data, vertical_form_data, offer_contracts):
        vendable_offers = Offer.objects.none()
        relevant_offers = Offer.objects.filter(contract__pk__in=offer_contracts.values_list('pk'))
        for offer in relevant_offers:
            if offer.product.product_group.vertical == form_data['vertical']:
                is_vendable, exceptions = offer.product.is_vendable(vertical_form_data)
                if is_vendable:
                    vendable_offers |= Offer.objects.filter(pk=offer.pk)
        return vendable_offers.distinct()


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
