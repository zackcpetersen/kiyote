from rest_framework import serializers

from integrations import models as integration_models


class ApiIntegrationContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.ApiIntegrationContract
        fields = '__all__'


class ApiIntegrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.ApiIntegration
        fields = '__all__'


class IntegrationSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.IntegrationSearch
        fields = '__all__'
