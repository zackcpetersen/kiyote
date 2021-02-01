from rest_framework import serializers

from clients.models import Client
from buyers.api.serializers import BuyerContractSerializer
from partners.api.serializers import PartnerContractSerializer


class ClientSerializer(serializers.ModelSerializer):
    buyercontract_set = BuyerContractSerializer(many=True, read_only=True)
    partnercontract_set = PartnerContractSerializer(many=True, read_only=True)

    class Meta:
        model = Client
        fields = ['name', 'id', 'slug', 'buyercontract_set', 'partnercontract_set']
        lookup_field = 'slug'


class ClientBasicSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ['id', 'name', 'slug']
