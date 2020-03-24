from rest_framework import serializers
from buyers.models import Offer
from partners.models import Campaign


class LeadSerializer(serializers.Serializer):
    data = serializers.CharField(max_length=2024)
    campaign = serializers.PrimaryKeyRelatedField(queryset=Campaign.objects.all())
    offer = serializers.PrimaryKeyRelatedField(queryset=Offer.objects.all())