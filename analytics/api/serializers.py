from rest_framework import serializers

from contracts.models import Contract
from leads.api.serializers import LeadModelSerializer


class AnalyticsBaseSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    id = serializers.IntegerField(required=False)
    parent = serializers.SerializerMethodField(required=False)
    lead_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    revenue = serializers.IntegerField()
    margin = serializers.IntegerField()
    payout = serializers.IntegerField()
    scrub_rate = serializers.DecimalField(max_digits=3, decimal_places=2)
    margin_percent = serializers.DecimalField(max_digits=3, decimal_places=2)

    def get_parent(self, contract):
        # TODO do we want parent id on offer_contracts??
        if isinstance(contract, Contract) and hasattr(contract.parent, 'id'):
            return contract.parent.id


class PartnerClientAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    partner_clients = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class BuyerClientAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    buyer_clients = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class PartnerContractAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    partner_contracts = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class BuyerContractAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    buyer_contracts = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class CampaignAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    campaigns = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class OfferContractAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    offer_contracts = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)
