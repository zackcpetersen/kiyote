from rest_framework import serializers

from integrations import models as integration_models


class ApiIntegrationContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.ApiIntegrationContract
        exclude = ['toggle_geo_inheritance', 'form', 'geo', 'parent']


class LeadHoopIntegrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.LeadHoopApiIntegration
        exclude = ['controller', 'form', 'save_model']


class IntegrationSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = integration_models.IntegrationSearch
        fields = '__all__'
