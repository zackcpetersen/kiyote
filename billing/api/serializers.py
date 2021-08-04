from rest_framework import serializers

from billing.aggregations import BillingAggregationController
from buyers.models import BuyerContract, OfferContract
from contracts.models import Contract
from partners.models import PartnerContract


class DateInitSerializer(serializers.Serializer):
    # This is an inheritable serializer that allows for self.start_date
    # and self.end_date - used in some serializer method fields below
    def __init__(self, *args, start_date=None, end_date=None, **kwargs):
        super(DateInitSerializer, self).__init__(*args, **kwargs)
        self.start_date = start_date
        self.end_date = end_date


class IdNameSerializer(DateInitSerializer):
    # Utility serializer used by many models to display
    # model.id and model.name in billing API
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class IdNameSlugSerializer(IdNameSerializer):
    slug = serializers.CharField(max_length=255, required=False)


class BaseTotalsSerializer(DateInitSerializer):
    lead_count = serializers.IntegerField(required=False)
    sold_count = serializers.IntegerField(required=False)
    revenue = serializers.IntegerField(required=False)


class IdNameSlugTotalsSerializer(IdNameSlugSerializer, BaseTotalsSerializer):
    pass


class ContractParentTotalsSerializer(IdNameSlugTotalsSerializer):
    parent = IdNameSerializer(required=False)
    descendant_contract_data = serializers.SerializerMethodField()

    def get_descendant_contract_data(self, contract):
        if isinstance(contract, Contract) and not isinstance(contract, OfferContract):
            if isinstance(contract, BuyerContract):
                traversal = 'offer_contracts__offer__lead'
            elif isinstance(contract, PartnerContract):
                traversal = 'campaign__lead'
            if contract.get_descendants():
                controller = BillingAggregationController(
                    traversal=traversal, start_date=self.start_date, end_date=self.end_date)
                queryset = contract.get_descendants(include_self=True)
                return BaseTotalsSerializer(controller.aggregate_queryset(queryset)).data


class BillingBaseSerializer(DateInitSerializer):
    totals = BaseTotalsSerializer()
    ancestors = serializers.SerializerMethodField(required=False)

    def get_ancestors(self, data):
        if hasattr(data, 'contract'):
            return IdNameSerializer(data.contract.get_ancestors(), many=True).data

    def get_contracts(self, data):
        if hasattr(data, 'contracts'):
            return ContractParentTotalsSerializer(data.contracts, many=True,
                                                  start_date=self.start_date,
                                                  end_date=self.end_date).data

    def get_descendants(self, data):
        if hasattr(data, 'descendants'):
            return ContractParentTotalsSerializer(data.descendants, many=True,
                                                  start_date=self.start_date,
                                                  end_date=self.end_date).data


class ClientsBillingSerializer(BillingBaseSerializer):
    clients = IdNameSlugTotalsSerializer(many=True)


class ContractsBillingSerializer(BillingBaseSerializer):
    client = IdNameSlugSerializer()
    contracts = ContractParentTotalsSerializer(many=True)
