from rest_framework import serializers

from partners.models import Campaign, Channel, PartnerContract, PricingTier, \
    PricingTierGroup


class CampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = ['contract', 'name', 'code', 'created_at', 'updated_at', 'client']


class PricingTierSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricingTier
        fields = '__all__'


class PricingTierGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = PricingTierGroup
        fields = '__all__'


class ChannelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Channel
        fields = '__all__'


class PartnerContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = '__all__'
        # fields = ['id', 'name', 'created_at', 'updated_at', 'ping_back_url', 'lft',
        #           'rght', 'tree_id', 'level', 'client', 'parent', 'caps', 'channel',
        #           'pricing_tier_group']
