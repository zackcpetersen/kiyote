from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer
from search.api.serializers import SearchOfferSerializer
from search.forms import SearchForm


class SearchView(views.APIView):
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            campaign = form.cleaned_data.get('campaign')
            partner_contract = campaign.contract
            postal_code = form.cleaned_data.get('postal_code')
            area_of_interest = form.cleaned_data.get('area_of_interest')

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

            brand_pks = set()
            for offer in vendable_offers:
                brand_pks.add(offer.product.brand.pk)
            num_brands = len(brand_pks)
            num_offers = vendable_offers.count()

            serializer = SearchOfferSerializer(vendable_offers, many=True)
            return Response({"brands": serializer.data,
                             "num_brands": num_brands,
                             "num_offers": num_offers})

        return Response(status=400, data=form.errors)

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
