from rest_framework import serializers

from buyers.models import Offer
from leads.models import Reason, RegexPieces, TransactionReasonMapping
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


class RegexPiecesSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegexPieces
        fields = '__all__'
