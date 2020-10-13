from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from caps.api.serializers import CapsSerializer
from contracts.models import ContractRelation


class ContractRelationSerializer(serializers.ModelSerializer):
    caps = CapsSerializer(many=False, read_only=True)

    class Meta:
        model = ContractRelation
        fields = '__all__'
        validators = [
            UniqueTogetherValidator(
                queryset=ContractRelation.objects.all(),
                fields=['buyer_contract', 'partner_contract']
            )
        ]


class SuppressionUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractRelation
        fields = ['id', 'suppressed', 'buyer_contract', 'partner_contract']
