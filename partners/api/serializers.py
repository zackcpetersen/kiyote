from rest_framework import serializers

from partners.models import PartnerContract, Campaign


class CampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = '__all__'


class PartnerContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerContract
        fields = ['name', 'client']

