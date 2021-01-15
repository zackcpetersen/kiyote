from rest_framework import serializers

from buyers.models import BuyerContract, BuyerGroup, OfferContract,  Offer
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


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)
    caps = CapsSerializer(many=False, read_only=True)
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    offer_contracts = serializers.SerializerMethodField()

    class Meta:
        model = BuyerContract
        fields = ['name', 'rpl', 'client', 'form', 'parent', 'caps', 'geo',
                  'deliveries', 'channels', 'buyer_group', 'revenue_method',
                  'status', 'scheduled_start', 'id', 'children', 'offer_contracts']

    def get_offer_contracts(self, buyer_contract):
        return OfferContract.objects.filter(
            parent=buyer_contract
        ).values_list('pk', flat=True)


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
