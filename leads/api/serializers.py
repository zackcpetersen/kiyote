from rest_framework import serializers

from leads.models import Lead, Reason, RegexPiece, ReasonMapping, Transaction

from django.db.models import Count

class LeadIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class LeadIdNameSlugSerializer(LeadIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class LeadIdNameCodeSerializer(LeadIdNameSerializer):
    code = serializers.CharField(max_length=255)

class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = '__all__'

class LeadSerializer(serializers.ModelSerializer):
    buyer_client_data = serializers.SerializerMethodField()
    buyer_contract_data = serializers.SerializerMethodField()
    offer_contract_data = serializers.SerializerMethodField()
    brand_data = serializers.SerializerMethodField()
    partner_client_data = serializers.SerializerMethodField()
    partner_contract_data = serializers.SerializerMethodField()
    campus_data = serializers.SerializerMethodField()
    campaign_data = serializers.SerializerMethodField()
    transactions = serializers.SerializerMethodField()

    class Meta:
        model = Lead
        fields = '__all__'

    def get_buyer_client_data(self, lead):
        if hasattr(lead, 'buyer_client'):
            return LeadIdNameSlugSerializer(lead.buyer_client).data

    def get_buyer_contract_data(self, lead):
        if hasattr(lead, 'buyer_contract'):
            return LeadIdNameSerializer(lead.buyer_contract).data

    def get_offer_contract_data(self, lead):
        if hasattr(lead, 'offer_contract'):
            return LeadIdNameSerializer(lead.offer_contract).data

    def get_brand_data(self, lead):
        if hasattr(lead, 'brand'):
            return LeadIdNameSerializer(lead.brand).data

    def get_partner_client_data(self, lead):
        if hasattr(lead, 'partner_client'):
            return LeadIdNameSlugSerializer(lead.partner_client).data

    def get_partner_contract_data(self, lead):
        if hasattr(lead, 'partner_contract'):
            return LeadIdNameSerializer(lead.partner_contract).data

    def get_campus_data(self, lead):
        if hasattr(lead, 'campus'):
            return LeadIdNameSerializer(lead.campus).data

    def get_campaign_data(self, lead):
        if hasattr(lead, 'campaign'):
            return LeadIdNameCodeSerializer(lead.campaign).data

    def get_transactions(self, lead):
        group_uuids = lead.transaction_set.all().distinct('group_uuid').values_list('group_uuid', flat=True)
        return [TransactionSerializer(lead.transaction_set.filter(group_uuid=group_uuid), many=True).data
                for group_uuid in group_uuids]


class LeadPageSerializer(LeadSerializer):
    vertical_data = serializers.SerializerMethodField()
    pricing_tier_group_data = serializers.SerializerMethodField()
    channel_data = serializers.SerializerMethodField()
    product_data = serializers.SerializerMethodField()

    def get_vertical_data(self, lead):
        if hasattr(lead, 'offer'):
            return lead.offer.product.product_group.vertical

    def get_pricing_tier_group_data(self, lead):
        if hasattr(lead.campaign.contract.pricing_tier_group, 'id'):
            return LeadIdNameSerializer(lead.campaign.contract.pricing_tier_group).data

    def get_channel_data(self, lead):
        if hasattr(lead.campaign.contract.channel, 'id'):
            return LeadIdNameSerializer(lead.campaign.contract.channel).data

    def get_product_data(self, lead):
        if hasattr(lead, 'offer'):
            return LeadIdNameSerializer(lead.offer.product).data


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




