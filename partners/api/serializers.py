from rest_framework import serializers

from caps.api.serializers import CapsSerializer
from contracts.api.serializers import TagSerializer
from partners.models import Campaign, Channel, PartnerContract, PricingTier, \
    PricingTierGroup, CampaignCodeAlternateId


class PartnerIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class PartnerIdNameSlugSerializer(PartnerIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class CampaignSerializer(serializers.ModelSerializer):
    client_data = serializers.SerializerMethodField()
    contract_data = serializers.SerializerMethodField()
    partner_ancestors = serializers.SerializerMethodField()

    class Meta:
        model = Campaign
        fields = ['contract', 'contract_data', 'code', 'name', 'created_at',
                  'updated_at', 'client', 'client_data', 'id',
                  'partner_ancestors', 'path']
        read_only_fields = ['code']

    def get_client_data(self, campaign):
        return PartnerIdNameSlugSerializer(campaign.contract.client).data

    def get_contract_data(self, campaign):
        return PartnerIdNameSerializer(campaign.contract).data

    def get_partner_ancestors(self, campaign):
        return PartnerIdNameSerializer(campaign.contract.get_ancestors(include_self=True), many=True).data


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


class CampaignCodeAlternateIdSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignCodeAlternateId
        fields = '__all__'


class PartnerContractBaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        exclude = ['lft', 'rght', 'tree_id', 'level']


class PartnerContractSerializer(PartnerContractBaseSerializer):
    client_data = serializers.SerializerMethodField()
    caps = CapsSerializer(read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    campaigns = serializers.SerializerMethodField()
    ancestors = serializers.SerializerMethodField()
    alternate_ids = serializers.SerializerMethodField()
    inherited_tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = PartnerContract
        exclude = ['lft', 'rght', 'tree_id', 'level']

    def get_campaigns(self, partner_contract):
        # TODO can you return the same info from partner contract?
        # didn't change the number of queries
        return partner_contract.campaign_set.values_list('pk',flat=True)
        # return Campaign.objects.filter(
        #     contract=partner_contract
        # ).distinct().values_list('pk', flat=True)

    def get_ancestors(self, contract):
        # Returns a DESCENDING list of contract ancestors
        return PartnerIdNameSerializer(contract.get_ancestors(), many=True).data

    def get_client_data(self, contract):
        return PartnerIdNameSlugSerializer(contract.client).data

    def get_alternate_ids(self, contract):
        return CampaignCodeAlternateIdSerializer(contract.get_alternate_ids(),
                                                 many=True).data


class PartnerContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = ['id', 'name', 'status']


class SchedulePartnerContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = ['id', 'name', 'status', 'activate_at']
