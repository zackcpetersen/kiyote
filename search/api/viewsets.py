from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer
from buyers.api.serializers import OfferSerializer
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

            parent_buyer_contracts = BuyerContract.objects.filter(
                parent__isnull=True)

            vendable_buyer_contracts_pks = set()
            self.find_vendable_buyer_contracts(request.GET,
                                               parent_buyer_contracts,
                                               partner_contract, postal_code,
                                               vendable_buyer_contracts_pks)

            self.check_geos(postal_code, vendable_buyer_contracts_pks)

            buyer_contracts = BuyerContract.objects.filter(
                pk__in=vendable_buyer_contracts_pks)

            vendable_offers = Offer.objects.filter(contract__in=buyer_contracts)

            serializer = OfferSerializer(vendable_offers, many=True)

            return Response({"offers": serializer.data})

        return Response(status=400, data=form.errors)

    def find_vendable_buyer_contracts(self, data, buyer_contracts,
                                      partner_contract, postal_code,
                                      vendable_buyer_contracts_pks):
        for buyer_contract in buyer_contracts:
            is_vendable, exceptions = buyer_contract.is_vendable(
                data, postal_code, partner_contract)
            print('{} - {}'.format(buyer_contract, exceptions))
            if is_vendable:
                if buyer_contract.offer_set.exists():
                    vendable_buyer_contracts_pks.add(buyer_contract.pk)
                children = buyer_contract.get_children()
                self.find_vendable_buyer_contracts(
                    data, children, partner_contract, postal_code,
                    vendable_buyer_contracts_pks)
            else:
                children = buyer_contract.get_children()
                self.find_vendable_buyer_contracts(
                    data, children, partner_contract, postal_code,
                    vendable_buyer_contracts_pks)

    def check_geos(self, postal_code, vendable_buyer_contract_pks):
        vendable_buyer_contracts = BuyerContract.objects.filter(
            pk__in=vendable_buyer_contract_pks)
        for buyer_contract in vendable_buyer_contracts:
            if not buyer_contract.has_postal_code(postal_code):
                vendable_buyer_contract_pks.remove(buyer_contract.pk)
