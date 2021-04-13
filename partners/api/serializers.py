from rest_framework import serializers

from caps.api.serializers import CapsSerializer
from partners.models import Campaign, Channel, PartnerContract, PricingTier, \
    PricingTierGroup


class IdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class IdNameSlugSerializer(IdNameSerializer):
    slug = serializers.CharField(max_length=255)


class CampaignSerializer(serializers.ModelSerializer):
    client_data = serializers.SerializerMethodField()
    contract_data = serializers.SerializerMethodField()
    partner_ancestors = serializers.SerializerMethodField()

    class Meta:
        model = Campaign
        fields = ['contract', 'contract_data', 'name', 'created_at',
                  'updated_at', 'client', 'client_data', 'id',
                  'partner_ancestors']
        read_only_fields = ['code', 'code_prefix']

    def get_client_data(self, campaign):
        return IdNameSlugSerializer(campaign.contract.client).data

    def get_contract_data(self, campaign):
        return IdNameSerializer(campaign.contract).data

    def get_partner_ancestors(self, campaign):
        return IdNameSerializer(campaign.contract.get_ancestors(include_self=True), many=True).data


class PricingTierSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricingTier
        fields = '__all__'


class PricingTierGroupSerializer(serializers.ModelSerializer):
    pricingtier_set = PricingTierSerializer(many=True, read_only=True)

    class Meta:
        model = PricingTierGroup
        fields = ['id', 'name', 'pricingtier_set']


class ChannelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Channel
        fields = '__all__'


class PartnerContractSerializer(serializers.ModelSerializer):
    client_data = serializers.SerializerMethodField()
    caps = CapsSerializer(many=False, read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    campaigns = serializers.SerializerMethodField()
    ancestors = serializers.SerializerMethodField()

    class Meta:
        model = PartnerContract
        fields = '__all__'

    def get_campaigns(self, partner_contract):
        return Campaign.objects.filter(
            contract=partner_contract
        ).distinct().values_list('pk', flat=True)

    def get_ancestors(self, contract):
        # Returns a DESCENDING list of contract ancestors
        return [IdNameSerializer(contr).data for contr in contract.get_ancestors()]

    def get_client_data(self, contract):
        return IdNameSlugSerializer(contract.client).data


class PartnerContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = ['id', 'name', 'status']


class SchedulePartnerContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = ['id', 'name', 'status', 'scheduled_start']
