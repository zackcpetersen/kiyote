from rest_framework import serializers

from caps.api.serializers import CapsSerializer
from partners.models import Campaign, Channel, PartnerContract, PricingTier, \
    PricingTierGroup


class CampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = ['contract', 'name', 'code', 'created_at', 'updated_at', 'client', 'id']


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
    caps = CapsSerializer(many=False, read_only=True)
    children = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    campaigns = serializers.SerializerMethodField('get_campaigns')

    class Meta:
        model = PartnerContract
        fields = '__all__'

    def get_campaigns(self, partner_contract):
        return Campaign.objects.filter(
            contract=partner_contract
        ).distinct().values_list('pk', flat=True)


class PartnerContractStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = ['id', 'name', 'status']


class SchedulePartnerContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = ['id', 'name', 'status', 'scheduled_start']
