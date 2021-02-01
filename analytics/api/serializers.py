from rest_framework import serializers

from clients.api.serializers import ClientBasicSerializer
from contracts.models import Contract
from leads.api.serializers import LeadModelSerializer


class AnalyticsBaseSerializer(serializers.Serializer):
    lead_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    revenue = serializers.IntegerField()
    margin = serializers.IntegerField()
    payout = serializers.IntegerField()
    scrub_rate = serializers.DecimalField(max_digits=3, decimal_places=2)
    margin_percent = serializers.DecimalField(max_digits=3, decimal_places=2)


class AnalyticsDetailSerializer(AnalyticsBaseSerializer):
    name = serializers.CharField(max_length=255, required=False)
    id = serializers.IntegerField(required=False)
    slug = serializers.CharField(max_length=255, required=False)


class AnalyticsParentSerializer(AnalyticsDetailSerializer):
    parent = serializers.SerializerMethodField(required=False)

    def get_parent(self, contract):
        if isinstance(contract, Contract) and hasattr(contract.parent, 'id'):
            return contract.parent.id


class ContractBasicSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=50)
    parent = serializers.IntegerField()


class PartnerClientAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    partner_clients = AnalyticsDetailSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class BuyerClientAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    buyer_clients = AnalyticsDetailSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class PartnerContractAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    partner_client = ClientBasicSerializer()
    partner_contracts = AnalyticsParentSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class BuyerContractAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    buyer_client = ClientBasicSerializer()
    buyer_contracts = AnalyticsParentSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class CampaignAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    partner_client = ClientBasicSerializer()
    partner_contract = ContractBasicSerializer()
    campaigns = AnalyticsParentSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class OfferContractAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    buyer_client = ClientBasicSerializer()
    buyer_contract = ContractBasicSerializer()
    offer_contracts = AnalyticsDetailSerializer(many=True)
    leads = LeadModelSerializer(many=True)
