from rest_framework import serializers

from buyers.models import Offer
from leads.models import Lead, Reason, RegexPiece, ReasonMapping
from partners.models import Campaign


class LeadSerializer(serializers.Serializer):
    data = serializers.CharField(max_length=2024)
    campaign = serializers.PrimaryKeyRelatedField(queryset=Campaign.objects.all())
    offer = serializers.PrimaryKeyRelatedField(queryset=Offer.objects.all())


class LeadModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = '__all__'


class ReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reason
        fields = '__all__'


class ReasonMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReasonMapping
        fields = '__all__'


class RegexPieceSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegexPiece
        fields = '__all__'
