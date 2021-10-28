from rest_framework import serializers

from clients.models import Client
from buyers.api.serializers import BuyerContractSerializer
from integrations.api.serializers import ApiIntegrationContractSerializer
from partners.api.serializers import PartnerContractSerializer


class BaseClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ['name', 'id', 'slug']


class ClientSerializer(BaseClientSerializer):
    buyercontracts = BuyerContractSerializer(many=True, read_only=True)
    partnercontracts = PartnerContractSerializer(many=True, read_only=True)
    apiintegrationcontracts = ApiIntegrationContractSerializer(many=True, read_only=True)

    class Meta:
        model = Client
        fields = ['name', 'id', 'slug', 'buyercontracts',
                  'partnercontracts', 'apiintegrationcontracts']
        lookup_field = 'slug'
