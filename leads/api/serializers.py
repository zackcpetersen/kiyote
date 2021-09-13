from rest_framework import serializers

from buyers.api.serializers import OfferSerializer
from integrations.api.serializers import IntegrationSearchSerializer
from leads import models as lead_models
from search.api.serializers import ParentSearchSerializer


class LeadIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class LeadIdNameSlugSerializer(LeadIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class LeadIdNameCodeSerializer(LeadIdNameSerializer):
    code = serializers.CharField(max_length=255)


class TransactionRelatedField(serializers.RelatedField):
    def to_representation(self, transaction):
        transaction_type = transaction.get_type_transaction
        transaction_type_name = type(transaction_type).__name__
        serializer = eval(transaction_type_name + 'Serializer')(transaction_type)
        # if isinstance(transaction.get_type_transaction, lead_models.ChannelTransaction):
        #     serializer = ChannelTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.DuplicateTransaction):
        #     serializer = DuplicateTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.GeoTransaction):
        #     serializer = GeoTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.FormTransaction):
        #     serializer = FormTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.CapTransaction):
        #     serializer = CapTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.SuppressionTransaction):
        #     serializer = SuppressionTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.BuyerGroupTransaction):
        #     serializer = BuyerGroupTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.PingBackTransaction):
        #     serializer = PingBackTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.DeliveryTransaction):
        #     serializer = DeliveryTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.RevenueTransaction):
        #     serializer = RevenueTransactionSerializer(transaction.get_type_transaction)
        # elif isinstance(transaction.get_type_transaction, lead_models.TestEmailTransaction):
        #     serializer = TestEmailTransactionSerializer(transaction.get_type_transaction)
        # else:
        #     raise Exception('Unexpected subclass type of Transaction object')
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
    class Meta:
        model = lead_models.DeliveryTransaction
        fields = '__all__'


class RevenueTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.RevenueTransaction
        fields = '__all__'


class TestEmailTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.TestEmailTransaction
        fields = '__all__'


class TestEmailTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.TestEmailTransaction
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
    transaction_set = TransactionRelatedField(many=True, read_only=True)

    class Meta:
        model = lead_models.Lead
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
    pricing_tier_group_data = serializers.SerializerMethodField()
    channel_data = serializers.SerializerMethodField()
    product_data = serializers.SerializerMethodField()
    vertical_data = serializers.SerializerMethodField()

    def get_pricing_tier_group_data(self, lead):
        if hasattr(lead.campaign.contract.pricing_tier_group, 'id'):
            return LeadIdNameSerializer(lead.campaign.contract.pricing_tier_group).data

    def get_channel_data(self, lead):
        if hasattr(lead.campaign.contract.channel, 'id'):
            return LeadIdNameSerializer(lead.campaign.contract.channel).data

    def get_product_data(self, lead):
        if hasattr(lead, 'offer'):
            return LeadIdNameSerializer(lead.offer.product).data

    def get_vertical_data(self, lead):
        if hasattr(lead, 'offer'):
            return lead.offer.contract.parent.vertical.name
        if hasattr(lead, 'api_contract'):
            return lead.api_contract.vertical.name


class ReasonSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.Reason
        fields = '__all__'


class ReasonMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.ReasonMapping
        fields = '__all__'


class RegexPieceSerializer(serializers.ModelSerializer):
    class Meta:
        model = lead_models.RegexPiece
        fields = '__all__'


class LeadDataSerializer(serializers.Serializer):
    parent_search = serializers.SerializerMethodField(required=False)
    offer_hash = serializers.CharField(required=False)
    offer = OfferSerializer(required=False)
    external_search = IntegrationSearchSerializer(required=False)
    lead_data = serializers.DictField(required=False)

    def get_parent_search(self, lead_data):
        parent_search = lead_data.get('search_id')
        if parent_search:
            return ParentSearchSerializer(parent_search).data
