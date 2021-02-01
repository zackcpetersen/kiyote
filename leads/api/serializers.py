from rest_framework import serializers

from leads.models import Lead, Reason, RegexPiece, ReasonMapping


class LeadBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = ['id', 'sold_at', 'revenue', 'payout',
                  'margin', 'campaign', 'offer']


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
