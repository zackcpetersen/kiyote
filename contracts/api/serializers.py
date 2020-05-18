from rest_framework import serializers

from contracts.models import ContractRelation


class ContractRelationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractRelation
        fields = '__all__'
