from rest_framework import serializers

from clients.models import Client
from buyers.api.serializers import BuyerContractBaseSerializer
from integrations.api.serializers import ApiIntegrationContractBaseSerializer
from partners.api.serializers import PartnerContractBaseSerializer


class BaseClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ['name', 'id', 'slug']


class ClientSerializer(BaseClientSerializer):
    buyercontracts = BuyerContractBaseSerializer(many=True, read_only=True)
    partnercontracts = PartnerContractBaseSerializer(many=True, read_only=True)
    apiintegrationcontracts = ApiIntegrationContractBaseSerializer(many=True, read_only=True)

    class Meta:
        model = Client
        fields = ['name', 'id', 'slug', 'buyercontracts',
                  'partnercontracts', 'apiintegrationcontracts']
        lookup_field = 'slug'
