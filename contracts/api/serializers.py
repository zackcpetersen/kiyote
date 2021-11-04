from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from accounts.models import User
from caps.api.serializers import CapsSerializer
from contracts.models import ContractRelation, Tag, Vertical
from forms.api.serializers import FormSerializer


class ContractRelationSerializer(serializers.ModelSerializer):
    caps = CapsSerializer(read_only=True)

    class Meta:
        model = ContractRelation
        fields = '__all__'
        validators = [
            UniqueTogetherValidator(
                queryset=ContractRelation.objects.all(),
                fields=['buyer_contract', 'partner_contract']
            ),
            UniqueTogetherValidator(
                queryset=ContractRelation.objects.all(),
                fields=['integration_contract', 'partner_contract']
            ),
        ]


class SuppressionUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractRelation
        fields = ['id', 'suppressed', 'buyer_contract', 'partner_contract', 'integration_contract']


class CopySuppressionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractRelation
        exclude = ['pricing_tier_group', 'caps']


class CopyContractRelationSerializer(serializers.Serializer):
    new_relations_created = CopySuppressionSerializer(many=True, read_only=True)
    existing_relations = CopySuppressionSerializer(many=True, read_only=True)


class VerticalSerializer(serializers.ModelSerializer):
    form = FormSerializer(read_only=True)

    class Meta:
        model = Vertical
        fields = '__all__'


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = '__all__'


class WatchedContractsSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['apiintegrationcontracts', 'offercontracts', 'buyercontracts', 'partnercontracts']
