from rest_framework import serializers

from contracts.models import Contract
from leads.api.serializers import LeadModelSerializer


class AnalyticsBaseTotalsSerializer(serializers.Serializer):
    lead_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    revenue = serializers.IntegerField()
    margin = serializers.IntegerField()
    payout = serializers.IntegerField()
    scrub_rate = serializers.DecimalField(max_digits=3, decimal_places=2)
    margin_percent = serializers.DecimalField(max_digits=3, decimal_places=2)


class AnalyticsDetailSerializer(AnalyticsBaseTotalsSerializer):
    name = serializers.CharField(max_length=255, required=False)
    id = serializers.IntegerField(required=False)
    slug = serializers.CharField(max_length=255, required=False)


class AnalyticsParentSerializer(AnalyticsDetailSerializer):
    parent = serializers.SerializerMethodField(required=False)

    def get_parent(self, contract):
        if isinstance(contract, Contract) and hasattr(contract.parent, 'id'):
            return contract.parent.id


class IdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class ClientBasicSerializer(IdNameSerializer):
    slug = serializers.CharField(max_length=255)


class ContractBasicSerializer(IdNameSerializer):
    parent = serializers.IntegerField()


class AnalyticsBaseSerializer(serializers.Serializer):
    totals = AnalyticsBaseTotalsSerializer()
    leads = LeadModelSerializer(many=True)


class PartnerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    partner_clients = AnalyticsDetailSerializer(many=True)


class BuyerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    buyer_clients = AnalyticsDetailSerializer(many=True)


class PartnerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    partner_client = ClientBasicSerializer()
    partner_contracts = AnalyticsParentSerializer(many=True)


class BuyerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    buyer_client = ClientBasicSerializer()
    buyer_contracts = AnalyticsParentSerializer(many=True)


class CampaignAnalyticsSerializer(AnalyticsBaseSerializer):
    partner_client = ClientBasicSerializer()
    partner_contract = ContractBasicSerializer()
    campaigns = AnalyticsParentSerializer(many=True)


class OfferContractAnalyticsSerializer(AnalyticsBaseSerializer):
    buyer_client = ClientBasicSerializer()
    buyer_contract = ContractBasicSerializer()
    offer_contracts = AnalyticsDetailSerializer(many=True)


class LeadSearchSerializer(serializers.Serializer):
    leads = LeadModelSerializer(many=True)
