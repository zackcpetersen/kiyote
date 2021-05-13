from rest_framework.authentication import SessionAuthentication, \
    BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer, OfferContract
from contracts import constants as contract_constants
from integrations.controllers.leadhoop.controller import LeadHoopController
from integrations.models import ApiIntegrationContract
from products import constants as products_constants
from products.models.core_models import Brand
from search.api.serializers import SearchBrandSerializer, \
    SearchBuyerContractSerializer, SearchOfferContractSerializer, \
    SearchOfferSerializer
from search.forms import SearchForm


class SearchView(views.APIView):
    # authentication_classes = [SessionAuthentication, BasicAuthentication]
    # permission_classes = [IsAuthenticated]

    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            brands_dict = {}
            vertical_form = form.cleaned_data['vertical_form']
            if vertical_form.is_valid():
                # internal_offers = self.find_internal_offers(form.cleaned_data, vertical_form.cleaned_data)
                external_results = self.find_api_offers(form.cleaned_data, vertical_form.cleaned_data)

                # TODO maybe this approach?
                brands_dict.update(
                    # **internal_offers,
                    **external_results)
                return Response(brands_dict)
            return Response(status=400, data=vertical_form.errors)
        return Response(status=400, data=form.errors)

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

    def find_api_offers(self, form_data, vertical_form_data):
        active_api_contracts = ApiIntegrationContract.objects.filter(status=contract_constants.STATUS_ACTIVE)
        vendable_api_contracts = ApiIntegrationContract.objects.none()
        for api_contract in active_api_contracts:
            is_vendable, exceptions = api_contract.is_vendable(vertical_form_data, form_data['campaign'].contract)
            if is_vendable:
                vendable_api_contracts |= ApiIntegrationContract.objects.filter(pk=api_contract.pk)

        # return vendable_api_contracts
        data = {**form_data, **vertical_form_data}
        return self.api_search(vendable_api_contracts, data)

    @staticmethod
    def api_search(vendable_api_contracts, data):
        external_results = {'external_results': []}
        for api_contract in vendable_api_contracts:
            integration = api_contract.apiintegration.api_name
            controller = eval(integration.controller)(data, api_contract)
            results = controller.parsed_response if controller.parsed_response else controller.errors
            external_results['external_results'].append(results)
        return external_results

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

        brand_serializer = SearchBrandSerializer(vendable_brands, many=True)
        brands_dict = {
            "brands": brand_serializer.data,
            "num_brands": num_brands,
            "num_offers": num_offers
        }

        for brand in brands_dict.get('brands'):
            vendable_brand_buyer_contracts = vendable_buyer_contracts.filter(
                offer_contracts__offer__product__product_group__brand=brand.get(
                    'brand_id'))
            buyer_contract_serializer = SearchBuyerContractSerializer(
                vendable_brand_buyer_contracts, many=True)
            brand.update({'buyer_contracts': buyer_contract_serializer.data})

            for buyer_contract in brand.get('buyer_contracts'):
                vendable_buyer_offer_contracts = vendable_offer_contracts.filter(
                    parent=buyer_contract.get('contract_id'))
                offer_contract_serializer = SearchOfferContractSerializer(
                    vendable_buyer_offer_contracts, many=True)
                buyer_contract.update({
                    'offer_contracts': offer_contract_serializer.data})

                for offer_contract in buyer_contract.get(
                        'offer_contracts'):
                    vendable_contract_offers = vendable_offers.filter(
                        contract=offer_contract.get('contract_id'))
                    offer_serializer = SearchOfferSerializer(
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

    @staticmethod
    def find_vendable_offers(data, vertical, vendable_offer_contract_offers,
                             vendable_offers_pks):
        for offer in vendable_offer_contract_offers:
            if offer.contract.parent.vertical.name == vertical:
                is_vendable, exceptions = offer.product.is_vendable(data)
                if is_vendable:
                    vendable_offers_pks.add(offer.pk)

    # @staticmethod
    # def get_vertical_search_form(vertical, request):
    #     form_name = products_constants.VERTICAL_SEARCH_FORMS.get(vertical)
    #     form = eval(form_name)(data=request.GET)
    #     return form

    # def find_vendable_buyer_contracts(self, data, buyer_contracts,
    #                                   partner_contract, postal_code,
    #                                   vendable_buyer_contracts_pks):
    #     for buyer_contract in buyer_contracts:
    #         is_vendable, exceptions = buyer_contract.is_vendable(
    #             data, postal_code, partner_contract)
    #         if is_vendable:
    #             if buyer_contract.offer_contracts.exists():
    #                 vendable_buyer_contracts_pks.add(buyer_contract.pk)
    #             children = buyer_contract.get_children()
    #             self.find_vendable_buyer_contracts(
    #                 data, children, partner_contract, postal_code,
    #                 vendable_buyer_contracts_pks)

    # @staticmethod
    # def find_vendable_offer_contracts(data, buyer_contracts,
    #                                   partner_contract, postal_code,
    #                                   vendable_offer_contract_pks):
    #     for buyer_contract in buyer_contracts:
    #         offer_contracts = buyer_contract.offer_contracts.all()
    #         for offer_contract in offer_contracts:
    #             is_vendable, exceptions = offer_contract.is_vendable(
    #                 data, postal_code, partner_contract)
    #             if is_vendable:
    #                 if offer_contract.offer:
    #                     vendable_offer_contract_pks.add(offer_contract.pk)
