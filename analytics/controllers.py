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
        self.csv_download = csv_download

    def generate_queryset(self):
        raise NotImplementedError()

    def generate_leads(self):
        return self.leads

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
        lead_date_range = Q(partnercontract__campaign__lead__created_at__range=(
            self.start_date, self.end_date))
        lead_count = NullIf(Count('partnercontract__campaign__lead', filter=lead_date_range), 0)
        sold_count = NullIf(Count('partnercontract__campaign__lead', filter=Q(
            partnercontract__campaign__lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('partnercontract__campaign__lead__revenue', filter=Q(
            partnercontract__campaign__lead__revenue__gt=0) & lead_date_range)
        margin = Sum('partnercontract__campaign__lead__margin', filter=Q(
            partnercontract__campaign__lead__margin__gt=0) & lead_date_range)
        payout = Sum('partnercontract__campaign__lead__payout', filter=Q(
            partnercontract__campaign__lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.totals = self.clients.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.clients = self.clients.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)


class BuyerClientQuerysetController(QuerysetBaseController):
    def __init__(self, *args, **kwargs):
        super(BuyerClientQuerysetController, self).__init__(*args, **kwargs)
        self.clients = Client.objects.filter(
            buyercontract__offer_contracts__offer__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(
            offer__contract__parent__client__in=self.clients)

    def generate_queryset(self):
        lead_date_range = Q(buyercontract__offer_contracts__offer__lead__created_at__range=(
            self.start_date, self.end_date))
        lead_count = NullIf(Count('buyercontract__offer_contracts__offer__lead', filter=lead_date_range), 0)
        sold_count = NullIf(Count('buyercontract__offer_contracts__offer__lead', filter=Q(
            buyercontract__offer_contracts__offer__lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('buyercontract__offer_contracts__offer__lead__revenue', filter=Q(
            buyercontract__offer_contracts__offer__lead__revenue__gt=0) & lead_date_range)
        margin = Sum('buyercontract__offer_contracts__offer__lead__margin', filter=Q(
            buyercontract__offer_contracts__offer__lead__margin__gt=0) & lead_date_range)
        payout = Sum('buyercontract__offer_contracts__offer__lead__payout', filter=Q(
            buyercontract__offer_contracts__offer__lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.totals = self.clients.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.clients = self.clients.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)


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
        lead_date_range = Q(campaign__lead__created_at__range=(
            self.start_date, self.end_date))
        lead_count = NullIf(Count('campaign__lead', filter=lead_date_range), 0)
        sold_count = NullIf(Count('campaign__lead', filter=Q(
            campaign__lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('campaign__lead__revenue', filter=Q(
            campaign__lead__revenue__gt=0) & lead_date_range)
        margin = Sum('campaign__lead__margin', filter=Q(
            campaign__lead__margin__gt=0) & lead_date_range)
        payout = Sum('campaign__lead__payout', filter=Q(
            campaign__lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.totals = self.contracts.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.contracts = self.contracts.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        # Would love to find a better way to get desc contract data and summarize it
        for contract in self.contracts:
            if contract.get_descendants():
                desc_data = contract.get_descendants(
                    include_self=True).aggregate(
                    lead_count=lead_count,
                    sold_count=sold_count,
                    revenue=revenue,
                    margin=margin,
                    payout=payout,
                    scrub_rate=scrub_rate,
                    margin_percent=margin_percent)
                desc_data['id'] = contract.id
                self.descendant_contract_data.append(desc_data)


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
        lead_date_range = Q(offer_contracts__offer__lead__created_at__range=(
            self.start_date, self.end_date))
        lead_count = NullIf(Count('offer_contracts__offer__lead', filter=lead_date_range), 0)
        sold_count = NullIf(Count('offer_contracts__offer__lead', filter=Q(
            offer_contracts__offer__lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('offer_contracts__offer__lead__revenue', filter=Q(
            offer_contracts__offer__lead__revenue__gt=0) & lead_date_range)
        margin = Sum('offer_contracts__offer__lead__margin', filter=Q(
            offer_contracts__offer__lead__margin__gt=0) & lead_date_range)
        payout = Sum('offer_contracts__offer__lead__payout', filter=Q(
            offer_contracts__offer__lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.totals = self.contracts.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.contracts = self.contracts.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        # Would love to find a better way to get desc contract data and summarize it
        for contract in self.contracts:
            if contract.get_descendants():
                desc_data = contract.get_descendants(
                    include_self=True).aggregate(
                    lead_count=lead_count,
                    sold_count=sold_count,
                    revenue=revenue,
                    margin=margin,
                    payout=payout,
                    scrub_rate=scrub_rate,
                    margin_percent=margin_percent)
                desc_data['id'] = contract.id
                self.descendant_contract_data.append(desc_data)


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
        lead_date_range = Q(lead__created_at__range=(self.start_date, self.end_date))
        lead_count = NullIf(Count('lead', filter=lead_date_range), 0)
        sold_count = NullIf(Count('lead', filter=Q(lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('lead__revenue', filter=Q(lead__revenue__gt=0) & lead_date_range)
        margin = Sum('lead__margin', filter=Q(lead__margin__gt=0) & lead_date_range)
        payout = Sum('lead__payout', filter=Q(lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.totals = self.campaigns.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.campaigns = self.campaigns.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        # Would love to find a better way to get desc contract data and summarize it
        lead_date_range = Q(campaign__lead__created_at__range=(self.start_date, self.end_date))
        lead_count = NullIf(Count('campaign__lead', filter=lead_date_range), 0)
        sold_count = NullIf(Count('campaign__lead', filter=Q(
            campaign__lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('campaign__lead__revenue', filter=Q(
            campaign__lead__revenue__gt=0) & lead_date_range)
        margin = Sum('campaign__lead__margin', filter=Q(
            campaign__lead__margin__gt=0) & lead_date_range)
        payout = Sum('campaign__lead__payout', filter=Q(
            campaign__lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.descendants = self.descendants.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        for contract in self.descendants:
            if contract.get_descendants():
                desc_data = contract.get_descendants(
                    include_self=True).aggregate(
                    lead_count=lead_count,
                    sold_count=sold_count,
                    revenue=revenue,
                    margin=margin,
                    payout=payout,
                    scrub_rate=scrub_rate,
                    margin_percent=margin_percent)
                desc_data['id'] = contract.id
                self.descendant_contract_data.append(desc_data)


class OfferContractQuerysetController(QuerysetBaseController):
    def __init__(self, buyer_contract, *args, **kwargs):
        super(OfferContractQuerysetController, self).__init__(*args, **kwargs)
        self.client = buyer_contract.client
        self.contract = buyer_contract
        self.descendants = buyer_contract.get_descendants(include_self=True)
        self.descendant_contract_data = []
        self.offer_contracts = OfferContract.objects.filter(
            parent__in=self.descendants, offer__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(offer__contract__in=self.offer_contracts)

    def generate_queryset(self):
        lead_date_range = Q(offer__lead__created_at__range=(self.start_date, self.end_date))
        lead_count = NullIf(Count('offer__lead', filter=lead_date_range), 0)
        sold_count = NullIf(Count('offer__lead', filter=Q(
            offer__lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('offer__lead__revenue', filter=Q(
            offer__lead__revenue__gt=0) & lead_date_range)
        margin = Sum('offer__lead__margin', filter=Q(
            offer__lead__margin__gt=0) & lead_date_range)
        payout = Sum('offer__lead__payout', filter=Q(
            offer__lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.totals = self.offer_contracts.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.offer_contracts = self.offer_contracts.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        # Would love to find a better way to get desc contract data and summarize it
        lead_date_range = Q(offer_contracts__offer__lead__created_at__range=(
            self.start_date, self.end_date))
        lead_count = NullIf(Count('offer_contracts__offer__lead',
                                  filter=lead_date_range), 0)
        sold_count = NullIf(Count('offer_contracts__offer__lead', filter=Q(
            offer_contracts__offer__lead__sold_at__isnull=False) & lead_date_range), 0)
        revenue = Sum('offer_contracts__offer__lead__revenue', filter=Q(
            offer_contracts__offer__lead__revenue__gt=0) & lead_date_range)
        margin = Sum('offer_contracts__offer__lead__margin', filter=Q(
            offer_contracts__offer__lead__margin__gt=0) & lead_date_range)
        payout = Sum('offer_contracts__offer__lead__payout', filter=Q(
            offer_contracts__offer__lead__payout__gt=0) & lead_date_range)
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.descendants = self.descendants.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        for contract in self.descendants:
            if contract.get_descendants():
                desc_data = contract.get_descendants(
                    include_self=True).aggregate(
                        lead_count=lead_count,
                        sold_count=sold_count,
                        revenue=revenue,
                        margin=margin,
                        payout=payout,
                        scrub_rate=scrub_rate,
                        margin_percent=margin_percent)
                desc_data['id'] = contract.id
                self.descendant_contract_data.append(desc_data)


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
