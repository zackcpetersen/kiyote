from rest_framework import serializers

from buyers.api.serializers import OfferSerializer
from deliveries.api.serializers import BuyerDeliverySerializer, IntegrationDeliverySerializer
from integrations.api.serializers import IntegrationSearchSerializer
from leads import models as lead_models
from leads import constants as lead_constants
from locations.models import Location
from organizations.models import Organization
from search.api.serializers import ParentSearchSerializer


# New Transaction Serializers must be same name as model with Serializer after it
# See TransactionRelatedField

class LeadIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class LeadIdNameSlugSerializer(LeadIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class LeadIdNameCodeSerializer(LeadIdNameSerializer):
    code = serializers.CharField(max_length=255)


class TransactionRelatedField(serializers.Serializer):
    def to_representation(self, transaction):
        # ex: model Transaction will become TransactionSerializer
        transaction_type = transaction.get_type_transaction
        transaction_type_name = type(transaction_type).__name__
        serializer = eval(transaction_type_name + 'Serializer')(transaction_type)
        return serializer.data


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.Transaction
        fields = '__all__'


class ChannelTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.ChannelTransaction
        fields = '__all__'


class DuplicateTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.DuplicateTransaction
        fields = '__all__'


class GeoTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.GeoTransaction
        fields = '__all__'


class FormTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.FormTransaction
        fields = '__all__'


class ScoringTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.ScoringTransaction
        fields = '__all__'


class CapTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.CapTransaction
        fields = '__all__'


class SuppressionTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.SuppressionTransaction
        fields = '__all__'


class BuyerGroupTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.BuyerGroupTransaction
        fields = '__all__'


class PingBackTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.PingBackTransaction
        fields = '__all__'


class DeliveryTransactionSerializer(serializers.ModelSerializer):
    mapping_id = serializers.SerializerMethodField()
    delivery = serializers.SerializerMethodField()
    revenue_method = serializers.SerializerMethodField()

    class Meta:
        model = lead_models.DeliveryTransaction
        fields = '__all__'

    def get_revenue_method(self, transaction):
        if transaction.lead.offer and transaction.buyer_delivery:
            return bool(transaction.lead.offer.contract.parent.revenue_method == transaction.buyer_delivery)
        elif transaction.lead.api_contract and transaction.integration_delivery:
            return bool(transaction.lead.api_contract.revenue_method == transaction.integration_delivery)

    def get_mapping_id(self, delivery):
        return delivery.mapping_id

    def get_delivery(self, transaction):
        if transaction.buyer_delivery:
            return BuyerDeliverySerializer(transaction.buyer_delivery).data
        elif transaction.integration_delivery:
            return IntegrationDeliverySerializer(transaction.integration_delivery).data
        raise serializers.ValidationError(f'Unknown delivery type for transaction object {transaction.pk}')


class RevenueTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.RevenueTransaction
        fields = '__all__'


class TestEmailTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.TestEmailTransaction
        fields = '__all__'


class LeadCommentSerializer(serializers.ModelSerializer):
    created_by_data = serializers.SerializerMethodField()

    class Meta:
        model = lead_models.LeadComment
        fields = '__all__'

    @staticmethod
    def get_created_by_data(comment):
        user = comment.created_by
        return {'id': user.id,
                'name': '{} {}'.format(user.first_name, user.last_name)}


class LeadSerializer(serializers.ModelSerializer):
    integration_client_data = serializers.SerializerMethodField()
    integration_contract_data = serializers.SerializerMethodField()
    buyer_client_data = serializers.SerializerMethodField()
    buyer_contract_data = serializers.SerializerMethodField()
    offer_contract_data = serializers.SerializerMethodField()
    brand_data = serializers.SerializerMethodField()
    partner_client_data = serializers.SerializerMethodField()
    partner_contract_data = serializers.SerializerMethodField()
    product_group_data = serializers.SerializerMethodField()
    campaign_data = serializers.SerializerMethodField()
    transaction_set = TransactionRelatedField(many=True, read_only=True)
    all_uuids = serializers.ReadOnlyField()
    active_uuid = serializers.ReadOnlyField()
    comments = LeadCommentSerializer(many=True, read_only=True)
    reason_data = serializers.SerializerMethodField()

    class Meta:
        model = lead_models.Lead
        fields = '__all__'

    def get_integration_client_data(self, lead):
        if hasattr(lead, 'integration_client'):
            return LeadIdNameSlugSerializer(lead.integration_client).data

    def get_integration_contract_data(self, lead):
        if hasattr(lead, 'integration_contract'):
            return LeadIdNameSerializer(lead.integration_contract).data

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

    def get_product_group_data(self, lead):
        if hasattr(lead, 'product_group'):
            return LeadIdNameSerializer(lead.product_group).data

    def get_campaign_data(self, lead):
        if hasattr(lead, 'campaign'):
            return LeadIdNameCodeSerializer(lead.campaign).data

    def get_reason_data(self, lead):
        if lead.reason:
            return LeadIdNameSerializer(lead.reason).data


class LeadPageSerializer(LeadSerializer):
    pricing_tier_group_data = serializers.SerializerMethodField()
    channel_data = serializers.SerializerMethodField()
    product_data = serializers.SerializerMethodField()
    vertical_data = serializers.SerializerMethodField()
    fusion_url = serializers.SerializerMethodField()

    def get_pricing_tier_group_data(self, lead):
        if hasattr(lead.campaign.contract.pricing_tier_group, 'id'):
            return LeadIdNameSerializer(lead.campaign.contract.pricing_tier_group).data

    def get_channel_data(self, lead):
        if lead.campaign.contract.channel:
            return LeadIdNameSerializer(lead.campaign.contract.channel).data

    def get_product_data(self, lead):
        if lead.offer:
            return LeadIdNameSerializer(lead.offer.product).data

    def get_vertical_data(self, lead):
        if lead.offer:
            return lead.offer.contract.parent.vertical.name
        if lead.api_contract:
            return lead.api_contract.vertical.name

    def get_fusion_url(self, lead):
        organization = Organization.objects.first()
        fusion_file_id = lead.data.get('fusion_file_id')
        if fusion_file_id and organization.fusion_slug:
            return f'{lead_constants.FUSION_URL}/{organization.fusion_slug}/files/{fusion_file_id}/'


class ReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.Reason
        fields = '__all__'


class RegexPieceSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.RegexPiece
        fields = '__all__'


class ReasonMappingSerializer(serializers.ModelSerializer):
    regex_pieces = RegexPieceSerializer(many=True, required=False)

    class Meta:
        model = lead_models.ReasonMapping
        fields = '__all__'


class LeadDataSerializer(serializers.Serializer):
    parent_search = serializers.SerializerMethodField(required=False)
    offer_hash = serializers.CharField(required=False)
    offer = OfferSerializer(required=False)
    external_search = IntegrationSearchSerializer(required=False)
    postal_code = serializers.SerializerMethodField()
    lead_data = serializers.DictField(required=False)

    def get_parent_search(self, lead_data):
        parent_search = lead_data.get('search_id')
        if parent_search:
            return ParentSearchSerializer(parent_search).data

    def get_postal_code(self, lead_data):
        postal = (lead_data.get('lead_data', {})).get('postal_code')
        # Postal can be either str or Location instance
        if isinstance(postal, Location):
            return postal.code
        return postal


class LookUpByPhoneSerializer(serializers.ModelSerializer):
    lead_id = serializers.IntegerField(source='pk')
    client_slug = serializers.SerializerMethodField()
    offer_contract_id = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(format='%Y-%m-%d %H:%M:%S%z')
    lead_sold = serializers.SerializerMethodField()
    product_group = serializers.SerializerMethodField()
    email = serializers.SerializerMethodField()

    class Meta:
        model = lead_models.Lead
        fields = ['created_at', 'lead_id', 'client_slug', 'offer_contract_id', 'lead_sold', 'product_group', 'email']

    def get_client_slug(self, lead):
        if lead.offer:
            return lead.offer.contract.client.slug

    def get_offer_contract_id(self, lead):
        if lead.offer:
            return lead.offer.contract.pk

    def get_lead_sold(self, lead):
        return bool(lead.sold_at)

    def get_product_group(self, lead):
        if lead.offer:
            return lead.offer.product.product_group_id

    def get_email(self, lead):
        return lead.lead_data.get('email')


class RestartStagesSerializer(serializers.Serializer):
    transactions = serializers.JSONField(read_only=True)
    async_stages = serializers.JSONField(read_only=True)
    transaction_group_uuid = serializers.CharField(read_only=True)


class BulkUpdateLeadSerializer(serializers.Serializer):
    leads = serializers.SerializerMethodField()
    field = serializers.ChoiceField(choices=lead_constants.ALLOWED_BULK_UPDATE_LEAD_FIELDS)
    value = serializers.SerializerMethodField()

    def get_leads(self, data):
        return data.get('leads').values_list('id', flat=True)

    def get_value(self, data):
        if hasattr(data.get('value'), 'id'):
            return data.get('value').id
        else:
            return data.get('value')
