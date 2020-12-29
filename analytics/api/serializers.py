from rest_framework import serializers

from clients.models import Client
from leads.models import Lead


class LeadModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        exclude = ['data']


class ClientModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        exclude = ['slug']


class AnalyticsLeadSerializer(serializers.Serializer):
    total_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    scrub_rate = serializers.DecimalField(max_digits=5, decimal_places=2, max_value=100)
    total_revenue = serializers.DecimalField(max_digits=20, decimal_places=2)
    total_payout = serializers.DecimalField(max_digits=20, decimal_places=2)
    total_margin = serializers.DecimalField(max_digits=20, decimal_places=2)
    leads = LeadModelSerializer(many=True, read_only=True)
    partner_clients = ClientModelSerializer(many=True, required=False, read_only=True)
    buyer_clients = ClientModelSerializer(many=True, required=False, read_only=True)
