from rest_framework.authentication import SessionAuthentication, BasicAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer
from buyers.api.serializers import BuyerContractSerializer, OfferSerializer
from partners.api.serializers import CampaignSerializer
from search.forms import SearchForm


class SearchView(views.APIView):
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            campaign = form.cleaned_data.get('campaign')
            # suppressed_buyer_contracts = set(campaign.contract.buyer_contract_relation.filter(suppressed=True).values_list('buyer_contract', flat=True))
            # need to filter top level contracts on broad / fast attributes
            # ie. status, not archived?, etc...
            partner_contract = campaign.contract
            #got all buyer contracts which have no parents (top level)
            buyer_contracts = BuyerContract.objects.filter(parent__isnull=True)

            valid_buyer_contracts_pks = set()

            self.check_valid_contracts(request.GET, buyer_contracts, partner_contract,
                                       valid_buyer_contracts_pks)

            buyer_contracts = BuyerContract.objects.filter(
                pk__in=valid_buyer_contracts_pks)

            available_offers = Offer.objects.filter(contract__in=buyer_contracts)

            serializer = OfferSerializer(available_offers, many=True)

            return Response({"offers": serializer.data})

        return Response(status=400, data=form.errors)

    def check_valid_contracts(self, data, buyer_contracts, partner_contract, valid_buyer_contracts):
        for buyer_contract in buyer_contracts:
            if not buyer_contract.is_suppressed(partner_contract):
                if not buyer_contract.is_capped:
                    if buyer_contract.form:
                        buyer_contract_form = buyer_contract.form.generate_search_form(data)
                        if buyer_contract_form.is_valid():
                            valid_buyer_contracts.add(buyer_contract.pk)
                            children = buyer_contract.get_children()
                            self.check_valid_contracts(data, children, partner_contract,
                                                       valid_buyer_contracts)
                        else:
                            print(buyer_contract_form.errors)
                    else:
                        valid_buyer_contracts.add(buyer_contract.pk)
                        children = buyer_contract.get_children()
                        self.check_valid_contracts(data, children, partner_contract,
                                                   valid_buyer_contracts)
