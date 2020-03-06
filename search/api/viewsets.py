from rest_framework import views
from rest_framework.response import Response

from buyers.models import BuyerContract, Offer
from buyers.api.serializers import BuyerContractSerializer
from partners.api.serializers import CampaignSerializer
from search.forms import SearchForm


class SearchView(views.APIView):
    def get(self, request):
        form = SearchForm(data=request.GET)
        if form.is_valid():
            campaign = form.cleaned_data.get('campaign')
            partner_contract = campaign.contract
            # need to filter top level contracts on broad / fast attributes
            # ie. status, not archived?, etc...

            #got all buyer contracts which have no parents (top level)
            buyer_contracts = BuyerContract.objects.filter(parent__isnull=True)
            valid_buyer_contracts_pks = set()
            self.check_valid_contracts(request.GET, buyer_contracts, valid_buyer_contracts_pks)
            # for buyer_contract in buyer_contracts:
            #     if buyer_contract.form:
            #         buyer_contract_form = buyer_contract.form.generate(request.GET)
            #         if buyer_contract_form.is_valid():
            #             print('valid')
            #             valid_buyer_contracts_pks.add(buyer_contract.pk)
            #             buyer_contract_descendants = buyer_contract.get_children()
            #
            #             for buyer_contract_descendant in buyer_contract_descendants:
            #                 if buyer_contract_descendant.form:
            #                     buyer_contract_descendant_form = buyer_contract_descendant.form.generate(request.GET)
            #                     if buyer_contract_descendant_form.is_valid():
            #                         valid_buyer_contracts_pks.add(
            #                             buyer_contract_descendant.pk)
            #                         print("valid decendent form")
            #                     else:
            #                         print("invalid decendant form")
            #                         # print(buyer_contract_descendant_form)
            #                         print(buyer_contract_descendant_form.errors)
            #             print(buyer_contract_descendants)
            #         else:
            #             print('invalid')

            buyer_contracts = BuyerContract.objects.filter(pk__in=valid_buyer_contracts_pks)
            serializer = BuyerContractSerializer(buyer_contracts, many=True)
            return Response({"contracts": serializer.data})
        return Response(status=400, data=form.errors)

    def check_valid_contracts(self, data, buyer_contracts, valid_buyer_contracts):
        for buyer_contract in buyer_contracts:
            print(buyer_contract)
            if buyer_contract.form:
                buyer_contract_form = buyer_contract.form.generate(data)
                if buyer_contract_form.is_valid():
                    valid_buyer_contracts.add(buyer_contract.pk)
                    children = buyer_contract.get_children()
                    self.check_valid_contracts(data, children, valid_buyer_contracts)
                else:
                    print(buyer_contract_form.errors)
            else:
                valid_buyer_contracts.add(buyer_contract.pk)
                children = buyer_contract.get_children()
                self.check_valid_contracts(data,
                                                  children,
                                                  valid_buyer_contracts)
