from rest_framework import serializers

from buyers.models import Offer, BuyerContract, BuyerGroup, OfferContract
from caps.api.serializers import CapsSerializer
from deliveries.api.serializers import BuyerDeliverySerializer
from forms.api.serializers import FormSerializer


class OfferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offer
        fields = ['name', 'pk', 'contract', 'product', 'id']


class OfferContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)
    caps = CapsSerializer(many=False, read_only=True)

    class Meta:
        model = OfferContract
        fields = ['name', 'client', 'form', 'parent', 'caps', 'geo',
                  'status', 'scheduled_start', 'id']


class BuyerContractGroupSerializer(serializers.ModelSerializer):
    contract = serializers.SerializerMethodField('contract_id')
    buyer_group_name = serializers.SerializerMethodField('group_name')

    class Meta:
        model = BuyerContract
        fields = ['contract', 'buyer_group', 'buyer_group_name']

    def contract_id(self, contract):
        return contract.id

    def group_name(self, contract):
        return contract.buyer_group.name


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)
    caps = CapsSerializer(many=False, read_only=True)
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    inherited_buyer_group = BuyerContractGroupSerializer(many=False, read_only=True)
    descendant_buyer_groups = BuyerContractGroupSerializer(many=True, read_only=True)

    class Meta:
        model = BuyerContract
        fields = ['name', 'rpl', 'client', 'form', 'parent', 'caps', 'geo',
                  'deliveries', 'channels', 'buyer_group', 'inherited_buyer_group',
                  'descendant_buyer_groups', 'revenue_method', 'status',
                  'scheduled_start', 'id', 'children', 'descendants']


class BuyerGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerGroup
        fields = ['id', 'name']


class BuyerContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerContract
        fields = ['id', 'name', 'status', 'scheduled_start']


class OfferContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = OfferContract
        fields = ['id', 'name', 'status', 'scheduled_start']
