from rest_framework import serializers

from leads.api.serializers import LeadModelSerializer

class AnalyticsBaseSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    id = serializers.IntegerField(required=False)
    lead_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    revenue = serializers.IntegerField()
    margin = serializers.IntegerField()
    payout = serializers.IntegerField()
    scrub_rate = serializers.DecimalField(max_digits=3, decimal_places=2)
    margin_percent = serializers.DecimalField(max_digits=3, decimal_places=2)


class BuyerClientAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    buyer_clients = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class BuyerContractAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    buyer_contracts = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)


class OfferAnalyticsSerializer(serializers.Serializer):
    totals = AnalyticsBaseSerializer()
    offers = AnalyticsBaseSerializer(many=True)
    leads = LeadModelSerializer(many=True)
