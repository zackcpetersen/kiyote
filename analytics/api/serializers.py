from rest_framework import serializers

from contracts.models import Contract
from leads.api.serializers import LeadModelSerializer


class AnalyticsBaseTotalsSerializer(serializers.Serializer):
    lead_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    revenue = serializers.IntegerField()
    margin = serializers.IntegerField()
    payout = serializers.IntegerField()
    scrub_rate = serializers.DecimalField(max_digits=3, decimal_places=2)
    margin_percent = serializers.DecimalField(max_digits=3, decimal_places=2)


class AnalyticsDetailSerializer(AnalyticsBaseTotalsSerializer):
    name = serializers.CharField(max_length=255, required=False)
    id = serializers.IntegerField(required=False)
    slug = serializers.CharField(max_length=255, required=False)


class AnalyticsParentSerializer(AnalyticsDetailSerializer):
    parent = serializers.SerializerMethodField(required=False)

    def get_parent(self, contract):
        if isinstance(contract, Contract) and hasattr(contract.parent, 'id'):
            return contract.parent.id


class IdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class CampaignCodeSerializer(IdNameSerializer):
    code = serializers.CharField(max_length=255)


class IdNameSlugSerializer(IdNameSerializer):
    slug = serializers.CharField(max_length=255)


class ContractBasicSerializer(IdNameSerializer):
    parent = serializers.SerializerMethodField()

    def get_parent(self, contract):
        if hasattr(contract.parent, 'pk'):
            return contract.parent.pk


class LeadAnalyticsExportSerializer(LeadModelSerializer):
    # For csv exports
    buyer_client = serializers.SerializerMethodField(required=False)
    buyer_contract = serializers.SerializerMethodField(required=False)
    offer_contract = serializers.SerializerMethodField(required=False)
    brand = serializers.SerializerMethodField(required=False)

    partner_client = serializers.SerializerMethodField(required=False)
    partner_contract = serializers.SerializerMethodField(required=False)
    campus = serializers.SerializerMethodField(required=False)
    campaign = serializers.SerializerMethodField(required=False)
    campaign_code = serializers.SerializerMethodField(required=False)


class LeadAnalyticsSerializer(LeadModelSerializer):
    buyer_client = IdNameSlugSerializer(required=False)
    buyer_contract = IdNameSerializer(required=False)
    offer_contract = IdNameSerializer(required=False)
    brand = IdNameSerializer(required=False)

    partner_client = IdNameSlugSerializer(required=False)
    partner_contract = IdNameSerializer(required=False)
    campus = IdNameSerializer(required=False)
    campaign = CampaignCodeSerializer(required=False)


class AnalyticsBaseSerializer(serializers.Serializer):
    totals = AnalyticsBaseTotalsSerializer()
    leads = LeadAnalyticsSerializer(many=True)


class PartnerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    clients = AnalyticsDetailSerializer(many=True)


class BuyerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    clients = AnalyticsDetailSerializer(many=True)


class PartnerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contracts = AnalyticsParentSerializer(many=True)


class BuyerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contracts = AnalyticsParentSerializer(many=True)


class CampaignAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = ContractBasicSerializer()
    campaigns = AnalyticsParentSerializer(many=True)
    ancestors = serializers.SerializerMethodField()

    def get_ancestors(self, data):
        return [IdNameSerializer(contract).data for contract in data.contract.get_ancestors()]


class OfferContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = ContractBasicSerializer()
    offer_contracts = AnalyticsDetailSerializer(many=True)
    ancestors = serializers.SerializerMethodField()

    def get_ancestors(self, data):
        if data:
            return [IdNameSerializer(contract).data for contract in data.contract.get_ancestors()]


class CampaignLeadAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = ContractBasicSerializer()
    campaign = CampaignCodeSerializer()
    ancestors = serializers.SerializerMethodField()

    def get_ancestors(self, data):
        return [IdNameSerializer(contract).data for contract in data.contract.get_ancestors()]


class OfferContractLeadAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = ContractBasicSerializer()
    offer_contract = IdNameSerializer()
    buyer_ancestors = serializers.SerializerMethodField()

    def get_buyer_ancestors(self, data):
        return [IdNameSerializer(contract).data for contract in data.contract.get_ancestors()]
