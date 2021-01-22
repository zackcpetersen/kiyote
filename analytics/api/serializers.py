from rest_framework import serializers

from clients.models import Client
from leads.models import Lead


# TODO move these out of analytics and into their respective apps
class LeadModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        exclude = ['data']


class ClientModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        exclude = ['slug']


class AnalyticsLeadSerializer(serializers.Serializer):
    total_lead_count = serializers.IntegerField(read_only=True)
    sold_count = serializers.IntegerField(read_only=True)
    scrub_rate = serializers.DecimalField(max_digits=5, decimal_places=2, max_value=100, read_only=True)
    total_revenue = serializers.DecimalField(max_digits=20, decimal_places=2, read_only=True)
    total_payout = serializers.DecimalField(max_digits=20, decimal_places=2, read_only=True)
    total_margin = serializers.DecimalField(max_digits=20, decimal_places=2, read_only=True)
    partner_clients = ClientModelSerializer(many=True, required=False, read_only=True)
    buyer_clients = ClientModelSerializer(many=True, required=False, read_only=True)
    leads = LeadModelSerializer(many=True, read_only=True)
