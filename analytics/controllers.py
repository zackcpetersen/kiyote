import datetime
import csv
from typing import Dict, List

from django.db.models import Sum, Q

from analytics.api.serializers import AnalyticsLeadSerializer
from clients.models import Client
from leads.models import Lead


class GenerateQuerysetController:
    def __init__(self, start_date, end_date, buyers=None,
                 partners=None, leads=Lead.objects.all()):
        self.start_date = start_date
        self.end_date = end_date
        self.buyers = buyers
        self.partners = partners
        self.leads = leads

        self.total_count = None
        self.sold_count = None
        self.scrub_rate = None
        self.partner_clients = None
        self.buyer_clients = None
        self.total_revenue = None
        self.total_margin = None
        self.total_payout = None

    # ---------- The following methods are chaining filters - these can be combined to filter a queryset ----------
    def set_date_range(self):
        self.leads = self.leads.filter(created_at__range=(self.start_date, self.end_date))

    def set_buyer_contracts(self):
        self.leads = self.leads.filter(offer__contract__in=self.buyers)

    def set_partner_contracts(self):
        self.leads = self.leads.filter(campaign__contract__in=self.partners)

    # ---------- The following should only be called after queryset filtering is complete ----------
    def set_partner_clients(self):
        # RETURNS CLIENT QUERYSET - Pass in filtered queryset to get back all clients that exist
        self.partner_clients = Client.objects.filter(partnercontract__campaign__lead__in=self.leads).distinct()
        return self.partner_clients

    def set_buyer_clients(self):
        # RETURNS CLIENT QUERYSET - Pass in filtered queryset to get back all clients that exist
        self.buyer_clients = Client.objects.filter(buyercontract__offer__lead__in=self.leads).distinct()
        return self.buyer_clients

    # ---------- The following methods cannot be chained with the others - these should be called last ----------
    def set_sold_count(self):
        self.sold_count = self.leads.filter(sold_at__isnull=False).count()
        return self.sold_count

    def set_total_count(self):
        self.total_count = self.leads.count()
        return self.total_count

    def set_scrub_rate(self):
        self.scrub_rate = (self.total_count - self.sold_count) / self.total_count * 100

    def aggregate_revenue(self):
        total_revenue = Sum('revenue', filter=Q(revenue__gt=0))  # is filtering out zero values more performant?
        self.total_revenue = self.leads.aggregate(total_revenue=total_revenue).get('total_revenue')
        return self.total_revenue

    def aggregate_margin(self):
        total_margin = Sum('margin', filter=Q(margin__gt=0))  # is filtering out zero values more performant?
        self.total_margin = self.leads.aggregate(total_margin=total_margin).get('total_margin')
        return self.total_margin

    def aggregate_payout(self):
        total_payout = Sum('payout', filter=Q(payout__gt=0))  # is filtering out zero values more performant?
        self.total_payout = self.leads.aggregate(total_payout=total_payout).get('total_payout')
        return self.total_payout


class AnalyticsQueryset(GenerateQuerysetController):
    def run_analytics(self):
        if self.buyers:
            self.set_buyer_contracts()
            self.set_buyer_clients()
        if self.partners:
            self.set_partner_contracts()
            self.set_partner_clients()
        self.set_total_count()
        self.set_sold_count()
        self.set_scrub_rate()
        self.aggregate_revenue()
        self.aggregate_payout()
        self.aggregate_margin()
        # self.generate_csv()

    def generate_csv(self):
        if self.leads:
            leads = AnalyticsLeadSerializer(self).data.get('leads')
            headers = leads[0].keys()
            csv_controller = GenerateCSVController(headers=headers, rows=leads)
            return csv_controller.csvfile
        return None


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
