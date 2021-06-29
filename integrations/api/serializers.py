from rest_framework import serializers

from caps.api.serializers import CapsSerializer
from forms.api.serializers import FormSerializer
from integrations import models as integration_models


class IntegrationIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class IntegrationIdNameSlugSerializer(IntegrationIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class ApiIntegrationContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(read_only=True)
    caps = CapsSerializer(read_only=True)
    client_data = serializers.SerializerMethodField()

    class Meta:
        model = integration_models.ApiIntegrationContract
        exclude = ['toggle_geo_inheritance', 'geo', 'parent']

    def get_client_data(self, integration_contract):
        return IntegrationIdNameSlugSerializer(integration_contract.client).data


class LeadHoopIntegrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.LeadHoopApiIntegration
        exclude = ['controller', 'form', 'save_model']


class IntegrationSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.IntegrationSearch
        fields = '__all__'
