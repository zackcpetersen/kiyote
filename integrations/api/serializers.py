from rest_framework import serializers

from caps.api.serializers import CapsSerializer
from buyers.api.serializers import BuyerIdNameSlugSerializer
from contracts.api.serializers import TagSerializer
from forms.api.serializers import FormSerializer
from integrations import models as integration_models


class IntegrationIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class IntegrationIdNameSlugSerializer(IntegrationIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class IntegrationBaseSerializer(serializers.ModelSerializer):
    type = serializers.SerializerMethodField()

    def get_type(self, integration):
        return integration.integration_type.__class__.__name__


class LeadHoopIntegrationSerializer(IntegrationBaseSerializer):
    class Meta:
        model = integration_models.LeadHoopApiIntegration
        exclude = ['created_at', 'updated_at', 'controller', 'form', 'save_model']


class LeadCurrentIntegrationSerializer(IntegrationBaseSerializer):
    class Meta:
        model = integration_models.LeadCurrentApiIntegration
        exclude = ['created_at', 'updated_at', 'controller', 'form', 'save_model']


class IntegrationRelatedSerializer(serializers.Serializer):
    def to_representation(self, integration):
        if hasattr(integration, 'leadhoopapiintegration'):
            return LeadHoopIntegrationSerializer(integration.integration_type).data
        if hasattr(integration, 'leadcurrentapiintegration'):
            return LeadCurrentIntegrationSerializer(integration.integration_type).data
        raise NotImplementedError('Unexpected subclass for integration')


class ApiIntegrationContractBaseSerializer(serializers.ModelSerializer):
    caps = CapsSerializer(read_only=True)
    apiintegration = IntegrationRelatedSerializer(read_only=True)
    client_data = serializers.SerializerMethodField()

    class Meta:
        model = integration_models.ApiIntegrationContract
        exclude = ['lft', 'rght', 'tree_id', 'level', 'parent']

    def get_client_data(self, integration_contract):
        return IntegrationIdNameSlugSerializer(integration_contract.client).data


class ApiIntegrationContractSerializer(ApiIntegrationContractBaseSerializer):
    form = FormSerializer(read_only=True)
    inherited_tags = TagSerializer(many=True, read_only=True)
    inherited_notes = serializers.ReadOnlyField()


class IntegrationSearchSerializer(serializers.ModelSerializer):
    client_data = serializers.SerializerMethodField(read_only=True)
    contract_data = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = integration_models.IntegrationSearch
        fields = '__all__'

    def get_client_data(self, search):
        return BuyerIdNameSlugSerializer(search.integration.contract.client).data

    def get_contract_data(self, search):
        contract_data = search.integration.contract
        return {'id': contract_data.id,
                'name': contract_data.name}
