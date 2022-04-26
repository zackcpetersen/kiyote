from rest_framework import serializers

from analytics.aggregations import AnalyticsAggregationController
from buyers.models import BuyerContract, OfferContract
from caps.api.serializers import CapsSerializer
from contracts.models import Contract
from leads.api.serializers import LeadSerializer
from leads.models import Lead
from partners.models import PartnerContract


class DateInitSerializer(serializers.Serializer):
    # This is an inheritable serializer that allows for self.start_date
    # and self.end_date - used in some serializer method fields below
    def __init__(self, *args, start_date=None, end_date=None, **kwargs):
        super(DateInitSerializer, self).__init__(*args, **kwargs)
        self.start_date = start_date
        self.end_date = end_date


class AnalyticsIdNameSerializer(serializers.Serializer):
    # Utility serializer used by many models to display
    # model.id and model.name in analytics API
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class AnalyticsIdNameSlugSerializer(AnalyticsIdNameSerializer):
    slug = serializers.CharField(max_length=255)


class AnalyticsCampaignCodeSerializer(AnalyticsIdNameSerializer):
    code = serializers.CharField(max_length=255)


class AnalyticsIdNameParentSerializer(AnalyticsIdNameSerializer):
    parent = AnalyticsIdNameSerializer()


class BaseTotalsSerializer(DateInitSerializer):
    lead_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    revenue = serializers.IntegerField()
    margin = serializers.IntegerField(required=False)
    payout = serializers.IntegerField(required=False)
    rejected_count = serializers.IntegerField(required=False)
    returned_count = serializers.IntegerField(required=False)
    scrub_rate = serializers.DecimalField(max_digits=3, decimal_places=2, required=False)
    margin_percent = serializers.DecimalField(max_digits=3, decimal_places=2, required=False)


class IdNameSlugTotalsSerializer(BaseTotalsSerializer):
    name = serializers.CharField(max_length=255, required=False)
    id = serializers.IntegerField(required=False)
    slug = serializers.CharField(max_length=255, required=False)


class ContractParentTotalsSerializer(IdNameSlugTotalsSerializer):
    parent = AnalyticsIdNameSerializer(required=False)
    campaign_count = serializers.IntegerField(required=False)
    offer_contract_count = serializers.IntegerField(required=False)
    descendant_contract_data = serializers.SerializerMethodField()

    def get_descendant_contract_data(self, contract):
        if isinstance(contract, Contract) and not isinstance(contract, OfferContract):
            if isinstance(contract, BuyerContract):
                traversal = 'offer_contracts__offer__lead'
            elif isinstance(contract, PartnerContract):
                traversal = 'campaign__lead'
            if contract.get_descendant_count():
                controller = AnalyticsAggregationController(
                    traversal=traversal, start_date=self.start_date, end_date=self.end_date)
                queryset = contract.get_descendants(include_self=True)
                return BaseTotalsSerializer(controller.aggregate_queryset(queryset)).data


class ContractTotalsSerializer(IdNameSlugTotalsSerializer):
    contract = AnalyticsIdNameSerializer(required=False)


class AnalyticsLeadSerializer(LeadSerializer):
    buyer_client = AnalyticsIdNameSlugSerializer(required=False)
    buyer_contract = AnalyticsIdNameSerializer(required=False)
    offer_contract = AnalyticsIdNameSerializer(required=False)
    brand = AnalyticsIdNameSerializer(required=False)

    integration_client = AnalyticsIdNameSlugSerializer(required=False)
    integration_contract = AnalyticsIdNameSerializer(required=False)

    partner_client = AnalyticsIdNameSlugSerializer(required=False)
    partner_contract = AnalyticsIdNameSerializer(required=False)
    product_group = AnalyticsIdNameSerializer(required=False)
    campaign = AnalyticsCampaignCodeSerializer(required=False)


class LeadSearchSerializer(DateInitSerializer):
    leads = AnalyticsLeadSerializer(many=True)
    invalid_ids = serializers.CharField(max_length=None, required=False)
    invalid_emails = serializers.CharField(max_length=None, required=False)


class AnalyticsBaseSerializer(DateInitSerializer):
    totals = BaseTotalsSerializer()
    leads = AnalyticsLeadSerializer(many=True, required=False)
    ancestors = serializers.SerializerMethodField(required=False)

    def get_ancestors(self, data):
        if hasattr(data, 'contract'):
            return AnalyticsIdNameSerializer(data.contract.get_ancestors(), many=True).data

    def get_contracts(self, data):
        if hasattr(data, 'contracts'):
            return ContractParentTotalsSerializer(data.contracts, many=True,
                                                  start_date=self.start_date,
                                                  end_date=self.end_date).data

    def get_descendants(self, data):
        if hasattr(data, 'descendants'):
            return ContractParentTotalsSerializer(data.descendants, many=True,
                                                  start_date=self.start_date,
                                                  end_date=self.end_date).data


class ClientSerializer(AnalyticsBaseSerializer):
    clients = IdNameSlugTotalsSerializer(many=True)


class ContractSerializer(AnalyticsBaseSerializer):
    client = AnalyticsIdNameSlugSerializer()
    contracts = serializers.SerializerMethodField()


class CampaignOfferContractBaseSerializer(AnalyticsBaseSerializer):
    client = AnalyticsIdNameSlugSerializer(required=False)
    contract = AnalyticsIdNameParentSerializer()
    descendants = serializers.SerializerMethodField()


class CampaignSerializer(CampaignOfferContractBaseSerializer):
    campaigns = ContractTotalsSerializer(many=True)


class OfferContractAnalyticsSerializer(CampaignOfferContractBaseSerializer):
    offer_contracts = ContractParentTotalsSerializer(many=True)


class AncestorIncludeSelfSerializer(AnalyticsBaseSerializer):
    # Override default get_ancestors serializer method to add include_self=True
    def get_ancestors(self, data):
        if hasattr(data, 'contract'):
            return AnalyticsIdNameSerializer(data.contract.get_ancestors(include_self=True), many=True).data


class CampaignLeadSerializerizer(AncestorIncludeSelfSerializer):
    client = AnalyticsIdNameSlugSerializer()
    contract = AnalyticsIdNameParentSerializer()
    campaign = AnalyticsCampaignCodeSerializer()


class OfferContractLeadSerializer(AncestorIncludeSelfSerializer):
    client = AnalyticsIdNameSlugSerializer()
    contract = AnalyticsIdNameParentSerializer()
    offer_contract = AnalyticsIdNameSerializer()


class IntegrationContractLeadSerializer(AncestorIncludeSelfSerializer):
    client = AnalyticsIdNameSlugSerializer()
    contract = AnalyticsIdNameSerializer()


class CapsClientDataSerializer(ContractParentTotalsSerializer):
    client_data = serializers.SerializerMethodField()
    caps = CapsSerializer()

    def get_client_data(self, contract):
        return AnalyticsIdNameSlugSerializer(contract.client).data


class DashboardBaseContractSerializer(DateInitSerializer):
    totals = BaseTotalsSerializer()
    clients = IdNameSlugTotalsSerializer(many=True)
    contracts = serializers.SerializerMethodField()

    def get_contracts(self, data):
        return CapsClientDataSerializer(data.contracts, many=True, start_date=self.start_date, end_date=self.end_date).data


class LeadExportSerializer(serializers.ModelSerializer):
    # For csv exports
    class Meta:
        model = Lead
        fields = '__all__'

    email = serializers.SerializerMethodField()
    first_name = serializers.SerializerMethodField()
    last_name = serializers.SerializerMethodField()
    phone = serializers.SerializerMethodField()
    city = serializers.SerializerMethodField()
    state = serializers.SerializerMethodField()
    postal_code = serializers.SerializerMethodField()

    ip_address = serializers.SerializerMethodField()
    scrub_reason = serializers.SerializerMethodField()
    is_sold = serializers.SerializerMethodField()

    buyer_client = serializers.SerializerMethodField()
    buyer_contract = serializers.SerializerMethodField()
    offer_contract = serializers.SerializerMethodField()
    brand = serializers.SerializerMethodField()

    partner_client = serializers.SerializerMethodField()
    partner_contract = serializers.SerializerMethodField()
    product_group = serializers.SerializerMethodField()
    campaign = serializers.SerializerMethodField()
    campaign_code = serializers.SerializerMethodField()

    sub_campaign = serializers.SerializerMethodField()
    sub_campaign2 = serializers.SerializerMethodField()

    reason = serializers.SerializerMethodField()

    def get_email(self, lead):
        return lead.lead_data.get('email')

    def get_first_name(self, lead):
        return lead.lead_data.get('first_name')

    def get_last_name(self, lead):
        return lead.lead_data.get('last_name')

    def get_phone(self, lead):
        return lead.lead_data.get('phone')

    def get_city(self, lead):
        return lead.lead_data.get('city')

    def get_state(self, lead):
        return lead.lead_data.get('state')

    def get_postal_code(self, lead):
        return lead.lead_data.get('postal_code')

    def get_ip_address(self, lead):
        return lead.lead_data.get('ip_address')

    def get_scrub_reason(self, lead):
        return lead.lead_data.get('scrub_reason')

    def get_is_sold(self, lead):
        return bool(lead.lead_data.get('sold_at'))

    def get_buyer_client(self, lead):
        if lead.buyer_client:
            return lead.buyer_client.name

    def get_buyer_contract(self, lead):
        if lead.buyer_contract:
            return lead.buyer_contract.name

    def get_offer_contract(self, lead):
        if lead.offer_contract:
            return lead.offer_contract.name

    def get_brand(self, lead):
        if lead.brand:
            return lead.brand.name

    def get_partner_client(self, lead):
        if lead.partner_client:
            return lead.partner_client.name

    def get_partner_contract(self, lead):
        if lead.partner_contract:
            return lead.partner_contract.name

    def get_product_group(self, lead):
        if lead.product_group:
            return lead.product_group.name

    def get_campaign(self, lead):
        if lead.campaign:
            return lead.campaign.name

    def get_campaign_code(self, lead):
        if lead.campaign:
            return lead.campaign.code

    def get_sub_campaign(self, lead):
        return lead.lead_data.get('sub_campaign')

    def get_sub_campaign2(self, lead):
        return lead.lead_data.get('sub_campaign2')

    def get_reason(self, lead):
        if lead.reason:
            return lead.reason.name
