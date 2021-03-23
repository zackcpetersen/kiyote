from rest_framework import serializers

from analytics.aggregations import AggregationController
from buyers.models import BuyerContract, OfferContract
from contracts.models import Contract
from leads.api.serializers import LeadModelSerializer
from leads.models import Lead
from partners.models import PartnerContract


class IdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class IdNameSlugSerializer(IdNameSerializer):
    slug = serializers.CharField(max_length=255)


class CampaignCodeSerializer(IdNameSerializer):
    code = serializers.CharField(max_length=255)


class IdNameParentSerializer(IdNameSerializer):
    parent = IdNameSerializer()


class AnalyticsBaseTotalsSerializer(serializers.Serializer):
    def __init__(self, *args, start_date=None, end_date=None, **kwargs):
        super(AnalyticsBaseTotalsSerializer, self).__init__(*args, **kwargs)
        self.start_date = start_date
        self.end_date = end_date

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
    parent = IdNameSerializer(required=False)
    campaign_count = serializers.IntegerField(required=False)
    offer_contract_count = serializers.IntegerField(required=False)
    descendant_contract_data = serializers.SerializerMethodField()

    def get_descendant_contract_data(self, contract):
        if isinstance(contract, Contract) and not isinstance(contract, OfferContract):
            if isinstance(contract, BuyerContract):
                traversal = 'offer_contracts__offer__lead'
            elif isinstance(contract, PartnerContract):
                traversal = 'campaign__lead'
            if contract.get_descendants():
                controller = AggregationController(traversal, self.start_date, self.end_date)
                queryset = contract.get_descendants(include_self=True)
                return AnalyticsBaseTotalsSerializer(controller.aggregate(queryset)).data


class AnalyticsContractSerializer(AnalyticsDetailSerializer):
    contract = IdNameSerializer(required=False)


class LeadAnalyticsSerializer(LeadModelSerializer):
    buyer_client = IdNameSlugSerializer(required=False)
    buyer_contract = IdNameSerializer(required=False)
    offer_contract = IdNameSerializer(required=False)
    brand = IdNameSerializer(required=False)

    partner_client = IdNameSlugSerializer(required=False)
    partner_contract = IdNameSerializer(required=False)
    campus = IdNameSerializer(required=False)
    campaign = CampaignCodeSerializer(required=False)


class LeadSearchSerializer(serializers.Serializer):
    leads = LeadAnalyticsSerializer(many=True)
    invalid_ids = serializers.CharField(max_length=None, required=False)
    invalid_emails = serializers.CharField(max_length=None, required=False)


class AnalyticsBaseSerializer(serializers.Serializer):
    def __init__(self, *args, start_date=None, end_date=None, **kwargs):
        super(AnalyticsBaseSerializer, self).__init__(*args, **kwargs)
        self.start_date = start_date
        self.end_date = end_date

    totals = AnalyticsBaseTotalsSerializer()
    leads = LeadAnalyticsSerializer(many=True)


class PartnerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    clients = AnalyticsDetailSerializer(many=True)


class BuyerClientAnalyticsSerializer(AnalyticsBaseSerializer):
    clients = AnalyticsDetailSerializer(many=True)


class PartnerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contracts = serializers.SerializerMethodField()

    def get_contracts(self, data):
        if hasattr(data, 'contracts'):
            return AnalyticsParentSerializer(data.contracts, many=True,
                                             start_date=self.start_date,
                                             end_date=self.end_date).data


class BuyerContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contracts = serializers.SerializerMethodField()

    def get_contracts(self, data):
        if hasattr(data, 'contracts'):
            return AnalyticsParentSerializer(data.contracts, many=True,
                                             start_date=self.start_date,
                                             end_date=self.end_date).data


class CampaignAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = IdNameParentSerializer()
    descendants = serializers.SerializerMethodField()
    campaigns = AnalyticsContractSerializer(many=True)

    def get_descendants(self, data):
        if hasattr(data, 'descendants'):
            return AnalyticsParentSerializer(data.descendants, many=True,
                                             start_date=self.start_date,
                                             end_date=self.end_date).data


class OfferContractAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = IdNameParentSerializer()
    descendants = serializers.SerializerMethodField()
    offer_contracts = AnalyticsParentSerializer(many=True)

    def get_descendants(self, data):
        if hasattr(data, 'descendants'):
            return AnalyticsParentSerializer(data.descendants, many=True,
                                             start_date=self.start_date,
                                             end_date=self.end_date).data


class CampaignLeadAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = IdNameParentSerializer()
    campaign = CampaignCodeSerializer()


class OfferContractLeadAnalyticsSerializer(AnalyticsBaseSerializer):
    client = IdNameSlugSerializer()
    contract = IdNameParentSerializer()
    offer_contract = IdNameSerializer()


class LeadAnalyticsExportSerializer(serializers.ModelSerializer):
    # For csv exports
    class Meta:
        model = Lead
        fields = '__all__'

    email = serializers.SerializerMethodField()
    buyer_client = serializers.SerializerMethodField()
    buyer_contract = serializers.SerializerMethodField()
    offer_contract = serializers.SerializerMethodField()
    brand = serializers.SerializerMethodField()

    partner_client = serializers.SerializerMethodField()
    partner_contract = serializers.SerializerMethodField()
    campus = serializers.SerializerMethodField()
    campaign = serializers.SerializerMethodField()
    campaign_code = serializers.SerializerMethodField()

    def get_email(self, lead):
        if 'email' in lead.data:
            return lead.data.get('email')

    def get_buyer_client(self, lead):
        if hasattr(lead, 'buyer_client'):
            return lead.buyer_client.name

    def get_buyer_contract(self, lead):
        if hasattr(lead, 'buyer_contract'):
            return lead.buyer_contract.name

    def get_offer_contract(self, lead):
        if hasattr(lead, 'offer_contract'):
            return lead.offer_contract.name

    def get_brand(self, lead):
        if hasattr(lead, 'brand'):
            return lead.brand.name

    def get_partner_client(self, lead):
        if hasattr(lead, 'partner_client'):
            return lead.partner_client.name

    def get_partner_contract(self, lead):
        if hasattr(lead, 'partner_contract'):
            return lead.partner_contract.name

    def get_campus(self, lead):
        if hasattr(lead, 'campus'):
            return lead.campus.name

    def get_campaign(self, lead):
        if hasattr(lead, 'campaign'):
            return lead.campaign.name

    def get_campaign_code(self, lead):
        if hasattr(lead, 'campaign'):
            return lead.campaign.code
