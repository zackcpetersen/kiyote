import datetime

from django.db.models import Count, ExpressionWrapper, FloatField, IntegerField, Sum, Q
from django.db.models.functions.comparison import NullIf

from analytics.api.serializers import LeadExportSerializer
from analytics.aggregations import AnalyticsAggregationController
from analytics.exceptions import NoLeadsException
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from contracts.constants import *
from integrations.models import ApiIntegrationContract
from leads.models import Lead
from neutron.controllers.aggregation_controller import BaseLeadFilterController
from neutron.controllers.csv_controller import GenerateCSVController
from partners.models import Campaign, PartnerContract


class AnalyticsBaseController(BaseLeadFilterController):
    def __init__(self, user, start_date=None, end_date=None, csv_download=False):
        super(AnalyticsBaseController, self).__init__(start_date, end_date)
        self.user = user
        filtered_leads = self.filter_leads_permission()
        self.leads = filtered_leads.filter(created_at__range=(
            self.start_date, self.end_date)
        ).select_related('campaign__contract__client',
                         'offer__product__product_group__brand',
                         'offer__product__product_group__campus',
                         'offer__product__product_group__employmentlocation',
                         'offer__contract__parent__client')
        self.csv_download = csv_download

    def filter_leads_permission(self):
        if self.user.is_admin:
            return Lead.objects.all()
        return Lead.objects.filter(
            Q(campaign__contract__client=self.user.client) |
            Q(offer__contract__parent__client=self.user.client))

    def filter_clients_permission(self):
        if self.user.is_admin:
            return Client.objects.all()
        return Client.objects.filter(pk=self.user.client.pk)

    def annotations(self, traversal,
                    queryset, totals=True,
                    campaign_traversal=None,
                    offer_contract_traversal=None):
        controller = AnalyticsAggregationController(traversal=traversal, start_date=self.start_date,
                                                    end_date=self.end_date, campaign_traversal=campaign_traversal,
                                                    offer_contract_traversal=offer_contract_traversal)
        if totals:
            self.totals = controller.aggregate_queryset(queryset)
        return controller.annotate_queryset(queryset)

    def generate_csv(self):
        if self.leads:
            leads = LeadExportSerializer(self.leads, many=True).data
            headers = leads[0].keys()
            rows = [lead.values() for lead in leads]
            filename = 'analytics_export_{}'.format(datetime.datetime.now())
            csv_controller = GenerateCSVController(headers=headers, rows=rows, filename=filename)
            return csv_controller.create_csv()
        raise NoLeadsException()


class PartnerClientAnalyticsController(AnalyticsBaseController):
    def __init__(self, *args, **kwargs):
        super(PartnerClientAnalyticsController, self).__init__(*args, **kwargs)
        filtered_clients = self.filter_clients_permission()
        self.clients = filtered_clients.filter(
            partnercontracts__campaign__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(
            campaign__contract__client__in=self.clients)

    def generate_queryset(self):
        traversal = 'partnercontracts__campaign__lead'
        self.clients = self.annotations(traversal, self.clients)


class BuyerClientAnalyticsController(AnalyticsBaseController):
    def __init__(self, *args, **kwargs):
        super(BuyerClientAnalyticsController, self).__init__(*args, **kwargs)
        filtered_clients = self.filter_clients_permission()
        self.clients = filtered_clients.filter(
            buyercontracts__offer_contracts__offer__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(
            offer__contract__parent__client__in=self.clients)

    def generate_queryset(self):
        traversal = 'buyercontracts__offer_contracts__offer__lead'
        self.clients = self.annotations(traversal, self.clients)


class IntegrationClientAnalyticsController(AnalyticsBaseController):
    def __init__(self, *args, **kwargs):
        super(IntegrationClientAnalyticsController, self).__init__(*args, **kwargs)
        filtered_clients = self.filter_clients_permission()
        self.clients = filtered_clients.filter(
            apiintegrationcontracts__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(
            api_contract__client__in=self.clients)

    def generate_queryset(self):
        traversal = 'apiintegrationcontracts__lead'
        self.clients = self.annotations(traversal, self.clients)


class PartnerContractAnalyticsController(AnalyticsBaseController):
    def __init__(self, client, *args, **kwargs):
        super(PartnerContractAnalyticsController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = PartnerContract.objects.filter(client=client).select_related('parent')
        self.leads = self.leads.filter(
            campaign__contract__in=self.contracts,
            created_at__range=(self.start_date, self.end_date))

    def generate_queryset(self):
        traversal = 'campaign__lead'
        campaign_traversal = 'campaign'
        self.contracts = self.annotations(traversal, self.contracts,
                                          campaign_traversal=campaign_traversal)


class BuyerContractAnalyticsController(AnalyticsBaseController):
    def __init__(self, client, *args, **kwargs):
        super(BuyerContractAnalyticsController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = BuyerContract.objects.filter(client=client).select_related('parent')
        self.leads = self.leads.filter(
            offer__contract__parent__in=self.contracts,
            created_at__range=(self.start_date, self.end_date))

    def generate_queryset(self):
        traversal = 'offer_contracts__offer__lead'
        offer_contract_traversal = 'offer_contracts'
        self.contracts = self.annotations(traversal, self.contracts,
                                          offer_contract_traversal=offer_contract_traversal)


class IntegrationContractAnalyticsController(AnalyticsBaseController):
    def __init__(self, client, *args, **kwargs):
        super(IntegrationContractAnalyticsController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = ApiIntegrationContract.objects.filter(client=client).select_related('parent')
        self.leads = self.leads.filter(
            api_contract__in=self.contracts,
            created_at__range=(self.start_date, self.end_date))

    def generate_queryset(self):
        traversal = 'lead'
        self.contracts = self.annotations(traversal, self.contracts)


class CampaignAnalyticsController(AnalyticsBaseController):
    def __init__(self, partner_contract, *args, **kwargs):
        super(CampaignAnalyticsController, self).__init__(*args, **kwargs)
        self.client = partner_contract.client
        self.contract = partner_contract
        self.descendants = partner_contract.get_descendants(include_self=True).select_related('parent')
        self.campaigns = Campaign.objects.filter(
            contract__in=self.descendants, lead__created_at__range=(
                self.start_date, self.end_date)).select_related('contract')
        self.leads = self.leads.filter(campaign__in=self.campaigns)

    def generate_queryset(self):
        traversal = 'lead'
        self.campaigns = self.annotations(traversal, self.campaigns)

        traversal = 'campaign__lead'
        campaign_traversal = 'campaign'
        self.descendants = self.annotations(traversal, self.descendants, totals=False,
                                            campaign_traversal=campaign_traversal)


class OfferContractAnalyticsController(AnalyticsBaseController):
    def __init__(self, buyer_contract, *args, **kwargs):
        super(OfferContractAnalyticsController, self).__init__(*args, **kwargs)
        self.client = buyer_contract.client
        self.contract = buyer_contract
        self.descendants = buyer_contract.get_descendants(include_self=True)
        self.offer_contracts = OfferContract.objects.filter(
            parent__in=self.descendants, offer__lead__created_at__range=(
                self.start_date, self.end_date)).select_related('parent')
        self.leads = self.leads.filter(offer__contract__in=self.offer_contracts)

    def generate_queryset(self):
        traversal = 'offer__lead'
        self.offer_contracts = self.annotations(traversal, self.offer_contracts)

        traversal = 'offer_contracts__offer__lead'
        offer_contract_traversal = 'offer_contracts'
        self.descendants = self.annotations(traversal, self.descendants, totals=False,
                                            offer_contract_traversal=offer_contract_traversal)


class LeadAnalyticsController(AnalyticsBaseController):
    def __init__(self, campaign, offer_contract, integration_contract, *args, **kwargs):
        super(LeadAnalyticsController, self).__init__(*args, **kwargs)

        if campaign:
            self.campaign = campaign
            self.contract = self.campaign.contract
            self.client = self.contract.client
            self.leads = self.leads.filter(campaign=campaign)

        if offer_contract:
            self.offer_contract = offer_contract
            self.contract = offer_contract.parent
            self.client = self.contract.client
            self.leads = self.leads.filter(offer__contract=offer_contract)

        if integration_contract:
            self.contract = integration_contract
            self.client = integration_contract.client
            self.leads = self.leads.filter(api_contract=integration_contract)

    def generate_queryset(self):
        lead_count = NullIf(Count('pk', output_field=IntegerField()), 0)
        sold_count = NullIf(Count('pk', filter=Q(
            sold_at__isnull=False), output_field=IntegerField()), 0)
        revenue = NullIf(Sum('revenue', output_field=FloatField()), 0.0)
        margin = NullIf(Sum('margin', output_field=FloatField()), 0.0)
        payout = NullIf(Sum('payout', output_field=FloatField()), 0.0)
        scrub_rate = ExpressionWrapper(((lead_count - sold_count) / lead_count * 100),
                                       output_field=IntegerField())
        margin_percent = ExpressionWrapper((margin / revenue), output_field=FloatField())

        self.totals = self.leads.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)


class LeadSearchController(AnalyticsBaseController):
    def __init__(self, leads, ids, emails, invalid_ids, invalid_emails, *args, **kwargs):
        super(LeadSearchController, self).__init__(*args, **kwargs)
        self.leads = leads
        self.ids = ids
        self.emails = emails
        self.invalid_ids = invalid_ids
        self.invalid_emails = invalid_emails

    def generate_queryset(self):
        pass


class DashboardIntegrationController(AnalyticsBaseController):
    def __init__(self, *args, **kwargs):
        super(DashboardIntegrationController, self).__init__(*args, **kwargs)
        self.contracts = ApiIntegrationContract.objects.filter(
            status__in=[STATUS_ACTIVE, STATUS_PAUSED]).select_related('client', 'caps', 'parent').prefetch_related(
            'caps__daycap_set', 'caps__monthcap_set')
        self.clients = Client.objects.filter(apiintegrationcontracts__in=self.contracts)

    def generate_queryset(self):
        traversal = 'apiintegrationcontracts__lead'
        self.clients = self.annotations(traversal, self.clients)
        contract_traversal = 'lead'
        self.contracts = self.annotations(contract_traversal, self.contracts)


class DashboardPartnerContractController(AnalyticsBaseController):
    def __init__(self, *args, **kwargs):
        super(DashboardPartnerContractController, self).__init__(*args, **kwargs)
        self.contracts = PartnerContract.objects.filter(
            status__in=[STATUS_ACTIVE, STATUS_PAUSED]).select_related('client', 'caps', 'parent').prefetch_related(
            'caps__daycap_set', 'caps__monthcap_set')
        self.clients = Client.objects.filter(partnercontracts__in=self.contracts)

    def generate_queryset(self):
        traversal = 'partnercontracts__campaign__lead'
        self.clients = self.annotations(traversal, self.clients, totals=False)
        contract_traversal = 'campaign__lead'
        campaign_traversal = 'campaign'
        self.contracts = self.annotations(contract_traversal, self.contracts,
                                          campaign_traversal=campaign_traversal)


class DashboardBuyerContractController(AnalyticsBaseController):
    def __init__(self, *args, **kwargs):
        super(DashboardBuyerContractController, self).__init__(*args, **kwargs)
        self.contracts = BuyerContract.objects.filter(
            status__in=[STATUS_ACTIVE, STATUS_PAUSED]).select_related('client', 'caps', 'parent').prefetch_related(
            'caps__daycap_set', 'caps__monthcap_set')
        self.clients = Client.objects.filter(buyercontracts__in=self.contracts)

    def generate_queryset(self):
        traversal = 'buyercontracts__offer_contracts__offer__lead'
        self.clients = self.annotations(traversal, self.clients, totals=False)
        contract_traversal = 'offer_contracts__offer__lead'
        offer_contract_traversal = 'offer_contracts'
        self.contracts = self.annotations(contract_traversal, self.contracts,
                                          offer_contract_traversal=offer_contract_traversal)
