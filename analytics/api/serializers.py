from rest_framework import serializers

from buyers.api.serializers import OfferContractBasicSerializer
from contracts.models import Contract
from leads.api.serializers import LeadModelSerializer
from partners.api.serializers import CampaignSerializer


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


class ClientBasicSerializer(IdNameSerializer):
    slug = serializers.CharField(max_length=255)


class ContractBasicSerializer(IdNameSerializer):
    parent = serializers.IntegerField()


class LeadAnalyticsSerializer(LeadModelSerializer):
    buyer_client = IdNameSerializer()
    buyer_contract = IdNameSerializer()
    offer_contract = IdNameSerializer()
    brand = IdNameSerializer()

    partner_client = IdNameSerializer()
    partner_contract = IdNameSerializer()
    campus = IdNameSerializer()
    campaign = IdNameSerializer()

    # buyer_client = serializers.SerializerMethodField()
    # buyer_contract = serializers.SerializerMethodField()
    # offer_contract = serializers.SerializerMethodField()
    # brand = serializers.SerializerMethodField()
    #
    # partner_client = serializers.SerializerMethodField()
    # partner_contract = serializers.SerializerMethodField()
    # campus = serializers.SerializerMethodField()
    # campaign = serializers.SerializerMethodField()
    #
    # @staticmethod
    # def get_buyer_client(lead):
    #     serializer = IdNameSerializer(lead.offer.contract.parent.client)
    #     return serializer.data
    #
    # @staticmethod
    # def get_buyer_contract(lead):
    #     serializer = IdNameSerializer(lead.offer.contract.parent)
    #     return serializer.data
    #
    # @staticmethod
    # def get_offer_contract(lead):
    #     serializer = IdNameSerializer(lead.offer.contract)
    #     return serializer.data
    #
    # @staticmethod
    # def get_brand(lead):
    #     serializer = IdNameSerializer(lead.offer.product.product_group.brand)
    #     return serializer.data
    #
    # @staticmethod
    # def get_partner_client(lead):
    #     serializer = IdNameSerializer(lead.campaign.contract.client)
    #     return serializer.data
    #
    # @staticmethod
    # def get_partner_contract(lead):
    #     serializer = IdNameSerializer(lead.campaign.contract)
    #     return serializer.data
    #
    # @staticmethod
    # def get_campus(lead):
    #     serializer = IdNameSerializer(lead.offer.product.product_group.campus)
    #     return serializer.data
    #
    # @staticmethod
    # def get_campaign(lead):
    #     serializer = IdNameSerializer(lead.campaign)
    #     return serializer.data


class AnalyticsBaseSerializer(serializers.Serializer):
    totals = AnalyticsBaseTotalsSerializer()
    leads = LeadAnalyticsSerializer(many=True)


class PartnerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    clients = AnalyticsDetailSerializer(many=True)


class BuyerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    clients = AnalyticsDetailSerializer(many=True)


class PartnerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = ClientBasicSerializer()
    contracts = AnalyticsParentSerializer(many=True)


class BuyerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = ClientBasicSerializer()
    contracts = AnalyticsParentSerializer(many=True)


class CampaignAnalyticsSerializer(AnalyticsBaseSerializer):
    client = ClientBasicSerializer()
    contract = ContractBasicSerializer()
    campaigns = AnalyticsParentSerializer(many=True)


class OfferContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = ClientBasicSerializer()
    contract = ContractBasicSerializer()
    offer_contracts = AnalyticsDetailSerializer(many=True)


class LeadAnalyticsSerializer(AnalyticsBaseSerializer):
    client = ClientBasicSerializer(required=False)
    contract = ContractBasicSerializer(required=False)
    campaign = CampaignSerializer(required=False)
    offer_contract = OfferContractBasicSerializer(required=False)
