from rest_framework import serializers

from buyers.models import Offer, BuyerContract
from caps.api.serializers import CapsSerializer
from contracts.models import ContractRelation
from deliveries.api.serializers import BuyerDeliverySerializer
from forms.api.serializers import FieldRelatedField, FormSerializer
from partners.api.serializers import ChannelSerializer


class OfferSerializer(serializers.ModelSerializer):
    form = FieldRelatedField(many=True, read_only=True)

    class Meta:
        model = Offer
        fields = ['name', 'id', 'contract', 'product', 'form', 'client']


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)
    caps = CapsSerializer(many=False, read_only=True)
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)
    channels = ChannelSerializer(many=True, read_only=True)

    class Meta:
        model = BuyerContract
        fields = ['name', 'client', 'form', 'parent', 'caps', 'geo', 'deliveries',
                  'channels', 'id']


class PartnerSuppressionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractRelation
        fields = '__all__'
