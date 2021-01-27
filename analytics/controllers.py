import datetime
import csv
from typing import Dict, List

from django.db.models import Count, Sum, Q
from django.db.models.functions.comparison import NullIf

from buyers.models import BuyerContract, OfferContract, Offer
from clients.models import Client
from leads.models import Lead
from partners.models import Campaign, PartnerContract


class QuerysetBaseController:
    def __init__(self, start_date=None, end_date=None):
        self.start_date = start_date
        self.end_date = end_date
        # TODO remove this here and handle in form?
        if not self.start_date:
            self.start_date = datetime.date.today()
        if not self.end_date:
            self.end_date = datetime.date.today() + \
                            datetime.timedelta(days=1)
        self.leads = Lead.objects.filter(
            created_at__range=(self.start_date, self.end_date))
        self.totals = {}

    def generate_queryset(self):
        raise NotImplementedError()

    def generate_leads(self):
        return self.leads

    # def generate_csv(self):
    #     if self.leads:
    #         leads = AnalyticsLeadSerializer(self).data.get('leads')
    #         headers = leads[0].keys()
    #         csv_controller = GenerateCSVController(headers=headers, rows=leads)
    #         return csv_controller.csvfile
    #     return None


class BuyerClientQuerysetController(QuerysetBaseController):
    def __init__(self, *args, **kwargs):
        super(BuyerClientQuerysetController, self).__init__(*args, **kwargs)
        self.buyer_clients = Client.objects.filter(
            buyercontract__offer_contracts__offer__lead__in=self.leads)
        self.leads = self.leads.filter(
            offer__contract__parent__client__in=self.buyer_clients)

    def generate_queryset(self):
        lead_count = NullIf(Count('buyercontract__offer_contracts__offer__lead'), 0)
        sold_count = NullIf(Count('buyercontract__offer_contracts__offer__lead', filter=Q(
            buyercontract__offer_contracts__offer__lead__sold_at__isnull=False)), 0)
        revenue = Sum('buyercontract__offer_contracts__offer__lead__revenue', filter=Q(
            buyercontract__offer_contracts__offer__lead__revenue__gt=0))
        margin = Sum('buyercontract__offer_contracts__offer__lead__margin', filter=Q(
            buyercontract__offer_contracts__offer__lead__margin__gt=0))
        payout = Sum('buyercontract__offer_contracts__offer__lead__payout', filter=Q(
            buyercontract__offer_contracts__offer__lead__payout__gt=0))
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.buyer_clients = self.buyer_clients.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.totals = self.buyer_clients.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)


class BuyerContractQuerysetController(QuerysetBaseController):
    def __init__(self, client, *args, **kwargs):
        super(BuyerContractQuerysetController, self).__init__(*args, **kwargs)
        self.client = client
        self.buyer_contracts = BuyerContract.objects.filter(client=client)
        self.leads = self.leads.filter(
            offer__contract__parent__in=self.buyer_contracts)

    def generate_queryset(self):
        lead_count = NullIf(Count('offer_contracts__offer__lead'), 0)
        sold_count = NullIf(Count('offer_contracts__offer__lead', filter=Q(
            offer_contracts__offer__lead__sold_at__isnull=False)), 0)
        revenue = Sum('offer_contracts__offer__lead__revenue', filter=Q(
            offer_contracts__offer__lead__revenue__gt=0))
        margin = Sum('offer_contracts__offer__lead__margin', filter=Q(
            offer_contracts__offer__lead__margin__gt=0))
        payout = Sum('offer_contracts__offer__lead__payout', filter=Q(
            offer_contracts__offer__lead__payout__gt=0))
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.buyer_contracts = self.buyer_contracts.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.totals = self.buyer_contracts.aggregate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)


class OfferContractQuerysetController(QuerysetBaseController):
    def __init__(self, buyer_contract, *args, **kwargs):
        super(OfferContractQuerysetController, self).__init__(*args, **kwargs)
        self.buyer_contract = buyer_contract
        self.offer_contracts = OfferContract.objects.filter(
            parent=self.buyer_contract)
        self.leads = self.leads.filter(
            offer__contract__parent=self.buyer_contract)

    def generate_queryset(self):
        lead_count = NullIf(Count('offer__lead'), 0)
        sold_count = NullIf(Count('offer__lead', filter=Q(offer__lead__sold_at__isnull=False)), 0)
        revenue = Sum('offer__lead__revenue', filter=Q(offer__lead__revenue__gt=0))
        margin = Sum('offer__lead__margin', filter=Q(offer__lead__margin__gt=0))
        payout = Sum('offer__lead__payout', filter=Q(offer__lead__payout__gt=0))
        scrub_rate = ((lead_count - sold_count) / lead_count * 100)
        margin_percent = (margin / revenue)

        self.offer_contracts = self.offer_contracts.annotate(
            lead_count=lead_count,
            sold_count=sold_count,
            revenue=revenue,
            margin=margin,
            payout=payout,
            scrub_rate=scrub_rate,
            margin_percent=margin_percent)

        self.totals = self.offer_contracts.aggregate(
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
        self.filename = filename if filename else 'analytics_export_{}'.format(datetime.date.today())
        self.csvfile = None

        self.create_csv()

    def create_csv(self):
        with open(self.filename, 'w', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=self.headers)
            writer.writeheader()

            for row in self.rows:
                writer.writerow(row)

        self.csvfile = csvfile
