from rest_framework import serializers

from buyers.models import Offer, BuyerContract, BuyerGroup
from caps.api.serializers import CapsSerializer
from deliveries.api.serializers import BuyerDeliverySerializer
from forms.api.serializers import FormSerializer


class OfferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Offer
        fields = ['name', 'pk', 'contract', 'product', 'client', 'id']


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)
    caps = CapsSerializer(many=False, read_only=True)
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    offers = serializers.SerializerMethodField('get_offers')

    class Meta:
        model = BuyerContract
        fields = ['name', 'rpl', 'client', 'form', 'parent', 'caps', 'geo',
                  'deliveries', 'channels', 'buyer_group', 'revenue_method',
                  'status', 'scheduled_start', 'id', 'children', 'offers']

    def get_offers(self, buyer_contract):
        return Offer.objects.filter(
            contract=buyer_contract
        ).distinct().values_list('pk', flat=True)


class BuyerGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerGroup
        fields = ['id', 'name']


class BuyerContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerContract
        fields = ['id', 'name', 'status']


class ScheduleBuyerContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerContract
        fields = ['id', 'name', 'status', 'scheduled_start']
