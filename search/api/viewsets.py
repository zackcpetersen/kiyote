from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer
from products import constants as products_constants
from products.models.core_models import Brand
from search.api.serializers import SearchBrandSerializer, SearchBuyerContractSerializer, SearchOfferSerializer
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
            area_of_interest = None

            form = self.get_vertical_search_form(vertical, request)
            if form.is_valid():
                area_of_interest = form.cleaned_data.get(
                    'area_of_interest')

            parent_buyer_contracts = BuyerContract.objects.filter(
                parent__isnull=True)

            vendable_buyer_contracts_pks = set()
            self.find_vendable_buyer_contracts(request.GET,
                                               parent_buyer_contracts,
                                               partner_contract, postal_code,
                                               vendable_buyer_contracts_pks)

            self.check_geos(postal_code, vendable_buyer_contracts_pks)

            vendable_buyer_contracts = BuyerContract.objects.filter(
                pk__in=vendable_buyer_contracts_pks).distinct()

            vendable_offers = Offer.objects.filter(
                contract__in=vendable_buyer_contracts).distinct()

            if area_of_interest:
                vendable_offers = self.check_area_of_interest(area_of_interest,
                                                              vendable_offers)

            vendable_offer_brand_pks = set()
            for offer in vendable_offers:
                vendable_offer_brand_pks.add(
                    offer.product.product_group.brand.pk)
            vendable_brands = Brand.objects.filter(
                pk__in=vendable_offer_brand_pks)
            num_brands = vendable_brands.count()
            num_offers = vendable_offers.count()

            brand_serializer = SearchBrandSerializer(vendable_brands,
                                                     many=True)
            brands_dict = {
                "brands": brand_serializer.data,
                "num_brands": num_brands,
                "num_offers": num_offers
            }
            for brand in brands_dict.get('brands'):
                vendable_brand_buyer_contracts = vendable_buyer_contracts.filter(
                    offer__product__product_group__brand=brand.get('brand_id'))
                buyer_contract_serializer = SearchBuyerContractSerializer(
                    vendable_brand_buyer_contracts, many=True)
                brand.update({'contracts': buyer_contract_serializer.data})
                for contract in brand.get('contracts'):
                    vendable_contract_offers = vendable_offers.filter(
                        contract=contract.get('contract_id'))
                    offer_serializer = SearchOfferSerializer(
                        vendable_contract_offers, many=True)
                    contract.update({"offers": offer_serializer.data})

            return Response(brands_dict)

        return Response(status=400, data=form.errors)

    def get_vertical_search_form(self, vertical, request):
        form_name = products_constants.VERTICAL_SEARCH_FORMS.get(vertical)
        form = eval(form_name)(data=request.GET)
        return form

    def find_vendable_buyer_contracts(self, data, buyer_contracts,
                                      partner_contract, postal_code,
                                      vendable_buyer_contracts_pks):
        for buyer_contract in buyer_contracts:
            is_vendable, exceptions = buyer_contract.is_vendable(
                data, postal_code, partner_contract)
            print('{} - {}'.format(buyer_contract, str(exceptions)))
            if is_vendable:
                if buyer_contract.offer_set.exists():
                    vendable_buyer_contracts_pks.add(buyer_contract.pk)
                children = buyer_contract.get_children()
                self.find_vendable_buyer_contracts(
                    data, children, partner_contract, postal_code,
                    vendable_buyer_contracts_pks)

    @staticmethod
    def check_geos(location, vendable_buyer_contract_pks):
        vendable_buyer_contracts = BuyerContract.objects.filter(
            pk__in=vendable_buyer_contract_pks)
        for buyer_contract in vendable_buyer_contracts:
            if not buyer_contract.has_location(location):
                vendable_buyer_contract_pks.remove(buyer_contract.pk)

    @staticmethod
    def check_area_of_interest(area_of_interest, vendable_offers):
        vendable_offer_pks = set()
        for offer in vendable_offers:
            if hasattr(offer.product, 'educationproduct') and offer.product.educationproduct.area_of_interest == area_of_interest:
                vendable_offer_pks.add(offer.pk)
        return Offer.objects.filter(pk__in=vendable_offer_pks).distinct()
