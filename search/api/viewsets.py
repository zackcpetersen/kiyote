from django.conf import settings

from rest_framework.authentication import SessionAuthentication, \
    BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer, OfferContract
from leads.models import Lead
from products import constants as products_constants
from products.models.core_models import Brand
from search.api.serializers import SearchBrandSerializer, \
    SearchBuyerContractSerializer, SearchOfferContractSerializer, \
    SearchOfferSerializer
from search.forms import SearchForm, SearchEducationForm


class SearchView(views.APIView):
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            campaign = form.cleaned_data.get('campaign')
            partner_contract = campaign.contract
            postal_code = form.cleaned_data.get('postal_code')
            vertical = form.cleaned_data.get('vertical')

            form = self.get_vertical_search_form(vertical, request)
            if form.is_valid():
                # get vendable_buyer_contracts
                parent_buyer_contracts = BuyerContract.objects.filter(
                    parent__isnull=True)
                vendable_buyer_contracts_pks = set()
                self.find_vendable_buyer_contracts(
                    request.GET, parent_buyer_contracts, partner_contract,
                    postal_code, vendable_buyer_contracts_pks)
                vendable_buyer_contracts = BuyerContract.objects.filter(
                    pk__in=vendable_buyer_contracts_pks).distinct()
                # exclude sister brands by offer id and previous lead submit
                # also exclude brands by minimum_rpl
                filtered_vendable_buyer_contracts = self.exclude_brands(
                    form, vendable_buyer_contracts)
                # get vendable_offer_contracts
                vendable_offer_contracts_pks = set()
                self.find_vendable_offer_contracts(
                    request.GET, filtered_vendable_buyer_contracts,
                    partner_contract, postal_code,
                    vendable_offer_contracts_pks)
                vendable_offer_contracts = OfferContract.objects.filter(
                    pk__in=vendable_offer_contracts_pks)

                # get vendable_offers from queryset of vendable_offer_contracts
                vendable_offers_pks = set()
                vendable_offer_contract_offers = Offer.objects.filter(
                    contract__in=vendable_offer_contracts).distinct()
                self.find_vendable_offers(request.GET,
                                          vertical,
                                          vendable_offer_contract_offers,
                                          vendable_offers_pks)
                vendable_offers = Offer.objects.filter(
                    pk__in=vendable_offers_pks).distinct()

                brands_dict = self._create_results(vendable_offers,
                                                   vendable_buyer_contracts,
                                                   vendable_offer_contracts)

                return Response(brands_dict)

        return Response(status=400, data=form.errors)

    def exclude_brands(self, form, vendable_buyer_contracts):
        sister_brand_filtered_buyer_contracts = self.exclude_sister_brands(
            form, vendable_buyer_contracts)
        rpl_filtered_buyer_contracts = self.exclude_minimum_rpl_brands(
            form, sister_brand_filtered_buyer_contracts)
        return rpl_filtered_buyer_contracts

    @staticmethod
    def exclude_sister_brands(form, vendable_buyer_contracts):
        exclude_sister_brands_by_offer_id = [o.pk for o in form.cleaned_data.get(
            'exclude_sister_brands_by_offer_id')]

        if form.cleaned_data.get('email'):
            submitted_leads = Lead.objects.filter(
                data__email=form.cleaned_data.get('email'))
            exclude_sister_brands_by_offer_id.extend(
                [lead.offer.pk for lead in submitted_leads])

        filtered_vendable_buyer_contracts = vendable_buyer_contracts.exclude(
            offer_contracts__offer__pk__in=exclude_sister_brands_by_offer_id)
        return filtered_vendable_buyer_contracts

    @staticmethod
    def exclude_minimum_rpl_brands(form, vendable_buyer_contracts):
        minimum_rpl = form.cleaned_data.get('minimum_rpl')
        filtered_vendable_buyer_contracts = vendable_buyer_contracts.exclude(
            rpl__lte=minimum_rpl)
        return filtered_vendable_buyer_contracts

    @staticmethod
    def _create_results(vendable_offers, vendable_buyer_contracts,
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

    @staticmethod
    def get_vertical_search_form(vertical, request):
        form_name = products_constants.VERTICAL_SEARCH_FORMS.get(vertical)
        form = eval(form_name)(data=request.GET)
        return form

    def find_vendable_buyer_contracts(self, data, buyer_contracts,
                                      partner_contract, postal_code,
                                      vendable_buyer_contracts_pks):
        for buyer_contract in buyer_contracts:
            is_vendable, exceptions = buyer_contract.is_vendable(
                data, postal_code, partner_contract)
            if is_vendable:
                if buyer_contract.offer_contracts.exists():
                    vendable_buyer_contracts_pks.add(buyer_contract.pk)
                children = buyer_contract.get_children()
                self.find_vendable_buyer_contracts(
                    data, children, partner_contract, postal_code,
                    vendable_buyer_contracts_pks)

    @staticmethod
    def find_vendable_offer_contracts(data, buyer_contracts,
                                      partner_contract, postal_code,
                                      vendable_offer_contract_pks):
        for buyer_contract in buyer_contracts:
            offer_contracts = buyer_contract.offer_contracts.all()
            for offer_contract in offer_contracts:
                is_vendable, exceptions = offer_contract.is_vendable(
                    data, postal_code, partner_contract)
                if is_vendable:
                    if offer_contract.offer:
                        vendable_offer_contract_pks.add(offer_contract.pk)

    @staticmethod
    def find_vendable_offers(data, vertical, vendable_offer_contract_offers,
                             vendable_offers_pks):
        for offer in vendable_offer_contract_offers:
            if offer.product.product_group.vertical == vertical:
                is_vendable, exceptions = offer.product.is_vendable(data)
                if is_vendable:
                    vendable_offers_pks.add(offer.pk)
