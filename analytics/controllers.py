import datetime
import csv
from typing import Dict, List

from django.db.models import Count, Sum, Q
from django.db.models.functions.comparison import NullIf
from django.http import HttpResponse

from analytics.api.serializers import LeadAnalyticsExportSerializer
from analytics.exceptions import NoLeadsException
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from leads.models import Lead
from partners.models import Campaign, PartnerContract


class QuerysetBaseController:
    def __init__(self, start_date, end_date, csv_download=False):
        self.start_date = start_date
        self.end_date = end_date
        self.leads = Lead.objects.filter(created_at__range=(
            self.start_date, self.end_date)
        ).select_related(
            'campaign__contract__client',
            'offer__product__product_group__brand',
            'offer__product__product_group__campus',
            'offer__contract__parent__client')
        self.totals = {}
        self.lead_count = None
        self.sold_count = None
        self.revenue = None
        self.margin = None
        self.payout = None
        self.scrub_rate = None
        self.margin_percent = None
        self.csv_download = csv_download

    def generate_queryset(self):
        raise NotImplementedError()

    def annotations(self, traversal, queryset, totals=True):
        date_filter = Q(**{traversal + '__created_at__range': (self.start_date, self.end_date)})
        sold_filter = Q(**{traversal + '__sold_at__isnull': False})
        rev_filter = Q(**{traversal + '__revenue__gt': 0})
        margin_filter = Q(**{traversal + '__margin__gt': 0})
        payout_filter = Q(**{traversal + '__payout__gt': 0})

        self.lead_count = NullIf(Count(traversal, filter=date_filter), 0)
        self.sold_count = NullIf(Count(traversal, filter=sold_filter & date_filter), 0)
        self.revenue = Sum(traversal + '__revenue', filter=rev_filter & date_filter)
        self.margin = Sum(traversal + '__margin', filter=margin_filter & date_filter)
        self.payout = Sum(traversal + '__payout', filter=payout_filter & date_filter)
        self.scrub_rate = ((self.lead_count - self.sold_count) / self.lead_count * 100)
        self.margin_percent = (self.margin / self.revenue)

        if totals:
            self.totals = queryset.aggregate(
                lead_count=self.lead_count,
                sold_count=self.sold_count,
                revenue=self.revenue,
                margin=self.margin,
                payout=self.payout,
                scrub_rate=self.scrub_rate,
                margin_percent=self.margin_percent)

        return queryset.annotate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            revenue=self.revenue,
            margin=self.margin,
            payout=self.payout,
            scrub_rate=self.scrub_rate,
            margin_percent=self.margin_percent)

    def descendant_contract_aggregations(self, contracts):
        for contract in contracts:
            if contract.get_descendants():
                desc_data = contract.get_descendants(
                    include_self=True).aggregate(
                    lead_count=self.lead_count,
                    sold_count=self.sold_count,
                    revenue=self.revenue,
                    margin=self.margin,
                    payout=self.payout,
                    scrub_rate=self.scrub_rate,
                    margin_percent=self.margin_percent)
                desc_data['id'] = contract.id
                self.descendant_contract_data.append(desc_data)

    def generate_csv(self):
        if self.leads:
            leads = LeadAnalyticsExportSerializer(self.leads, many=True).data
            headers = leads[0].keys()
            rows = [lead.values() for lead in leads]
            csv_controller = GenerateCSVController(headers=headers, rows=rows)
            return csv_controller.create_csv()
        raise NoLeadsException()


class PartnerClientQuerysetController(QuerysetBaseController):
    def __init__(self, *args, **kwargs):
        super(PartnerClientQuerysetController, self).__init__(*args, **kwargs)
        self.clients = Client.objects.filter(
            partnercontract__campaign__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(
            campaign__contract__client__in=self.clients)

    def generate_queryset(self):
        traversal = 'partnercontract__campaign__lead'
        self.clients = self.annotations(traversal, self.clients)


class BuyerClientQuerysetController(QuerysetBaseController):
    def __init__(self, *args, **kwargs):
        super(BuyerClientQuerysetController, self).__init__(*args, **kwargs)
        self.clients = Client.objects.filter(
            buyercontract__offer_contracts__offer__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(
            offer__contract__parent__client__in=self.clients)

    def generate_queryset(self):
        traversal = 'buyercontract__offer_contracts__offer__lead'
        self.clients = self.annotations(traversal, self.clients)


class PartnerContractQuerysetController(QuerysetBaseController):
    def __init__(self, client, *args, **kwargs):
        super(PartnerContractQuerysetController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = PartnerContract.objects.filter(client=client)
        self.descendant_contract_data = []
        self.leads = self.leads.filter(
            campaign__contract__in=self.contracts,
            created_at__range=(self.start_date, self.end_date))

    def generate_queryset(self):
        traversal = 'campaign__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.descendant_contract_aggregations(self.contracts)


class BuyerContractQuerysetController(QuerysetBaseController):
    def __init__(self, client, *args, **kwargs):
        super(BuyerContractQuerysetController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = BuyerContract.objects.filter(client=client)
        self.descendant_contract_data = []
        self.leads = self.leads.filter(
            offer__contract__parent__in=self.contracts,
            created_at__range=(self.start_date, self.end_date))

    def generate_queryset(self):
        traversal = 'offer_contracts__offer__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.descendant_contract_aggregations(self.contracts)


class CampaignQuerysetController(QuerysetBaseController):
    def __init__(self, partner_contract, *args, **kwargs):
        super(CampaignQuerysetController, self).__init__(*args, **kwargs)
        self.client = partner_contract.client
        self.contract = partner_contract
        self.descendants = partner_contract.get_descendants(include_self=True)
        self.descendant_contract_data = []
        self.campaigns = Campaign.objects.filter(
            contract__in=self.descendants, lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(campaign__in=self.campaigns)

    def generate_queryset(self):
        traversal = 'lead'
        self.campaigns = self.annotations(traversal, self.campaigns)

        traversal = 'campaign__lead'
        self.descendants = self.annotations(traversal, self.descendants, totals=False)
        self.descendant_contract_aggregations(self.descendants)


class OfferContractQuerysetController(QuerysetBaseController):
    def __init__(self, buyer_contract, *args, **kwargs):
        super(OfferContractQuerysetController, self).__init__(*args, **kwargs)
        self.client = buyer_contract.client
        self.contract = buyer_contract
        self.descendants = buyer_contract.get_descendants(include_self=True)
        self.descendant_contract_data = []
        self.offer_contracts = OfferContract.objects.filter(
            parent__in=self.descendants, offer__lead__created_at__range=(
                self.start_date, self.end_date)).select_related('parent')
        self.leads = self.leads.filter(offer__contract__in=self.offer_contracts)

    def generate_queryset(self):
        traversal = 'offer__lead'
        self.offer_contracts = self.annotations(traversal, self.offer_contracts)

        traversal = 'offer_contracts__offer__lead'
        self.descendants = self.annotations(traversal, self.descendants, totals=False)
        self.descendant_contract_aggregations(self.descendants)


class LeadQuerysetController(QuerysetBaseController):
    def __init__(self, campaign, offer_contract, *args, **kwargs):
        super(LeadQuerysetController, self).__init__(*args, **kwargs)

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

    def generate_queryset(self):
        lead_count = NullIf(Count('pk'), 0)
        sold_count = NullIf(Count('pk', filter=Q(sold_at__isnull=False)), 0)
        revenue = NullIf(Sum('revenue'), 0)
        margin = NullIf(Sum('margin'), 0)
        payout = NullIf(Sum('payout'), 0)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.totals = self.leads.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)


class GenerateCSVController:
    def __init__(self, headers: List[str], rows: List[Dict[str, str]], filename: str = None):
        self.headers = headers
        self.rows = rows
        self.filename = filename if filename else 'analytics_export_{}.csv'.format(datetime.date.today())

    def create_csv(self):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename={}'.format(self.filename)
        writer = csv.writer(response)
        writer.writerow(self.headers)

        for row in self.rows:
            writer.writerow(row)
        return response

#                                        /\   /\
#                                       //\\_//\\     ____
#                                       \_     _/    /   /
#                                        / * * \    /^^^]
#                                        \_\O/_/    [   ]
#                                         /   \_    [   /
#                                         \     \_  /  /
#                                          [ [ /  \/ _/
#                                         _[ [ \  /_/
