from rest_framework import serializers

from buyers.models import Offer
from leads.models import Reason, RegexType, TransactionReasonMapping
from partners.models import Campaign


class LeadSerializer(serializers.Serializer):
    data = serializers.CharField(max_length=2024)
    campaign = serializers.PrimaryKeyRelatedField(queryset=Campaign.objects.all())
    offer = serializers.PrimaryKeyRelatedField(queryset=Offer.objects.all())


class ReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reason
        fields = '__all__'


class TransactionReasonMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransactionReasonMapping
        fields = '__all__'


class RegexTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegexType
        fields = '__all__'
