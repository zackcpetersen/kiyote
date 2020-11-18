from rest_framework import serializers

from clients.models import Client
from buyers.models import BuyerContract
from partners.models import PartnerContract
from buyers.api.serializers import BuyerContractSerializer
from partners.api.serializers import PartnerContractSerializer


class ClientSerializer(serializers.ModelSerializer):
    buyercontract_set = serializers.SerializerMethodField('get_buyercontract_set')
    partnercontract_set = serializers.SerializerMethodField('get_partnercontract_set')

    def get_buyercontract_set(self, client):
        qs = BuyerContract.objects.root_nodes()
        qs.filter(client=client)
        serializer = BuyerContractSerializer(instance=qs, many=True)
        return serializer.data

    def get_partnercontract_set(self, client):
        qs = PartnerContract.objects.root_nodes()
        qs.filter(client=client)
        serializer = PartnerContractSerializer(instance=qs, many=True)
        return serializer.data

    class Meta:
        model = Client
        fields = ['name', 'id', 'slug', 'buyercontract_set', 'partnercontract_set']
        lookup_field = 'slug'
