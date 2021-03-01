from rest_framework import serializers

from leads.models import Lead, Reason, RegexPiece, ReasonMapping


class LeadModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = '__all__'

    def get_buyer_client(self, lead):
        return lead.buyer_client.name

    def get_buyer_contract(self, lead):
        return lead.buyer_contract.name

    def get_offer_contract(self, lead):
        return lead.offer_contract.name

    def get_brand(self, lead):
        return lead.brand.name

    def get_partner_client(self, lead):
        return lead.partner_client.name

    def get_partner_contract(self, lead):
        return lead.partner_contract.name

    def get_campus(self, lead):
        return lead.campus.name

    def get_campaign(self, lead):
        return lead.campaign.name

    def get_campaign_code(self, lead):
        return lead.campaign.code


class ReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reason
        fields = '__all__'


class ReasonMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReasonMapping
        fields = '__all__'


class RegexPieceSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegexPiece
        fields = '__all__'
