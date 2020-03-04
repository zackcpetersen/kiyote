from rest_framework import serializers

from clients.models import Client


class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ['name', 'slug', 'organization', 'buyercontract_set', 'partnercontract_set']
