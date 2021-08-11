import datetime

from billing.aggregations import BillingAggregationController
from billing import constants as billing_constants
from buyers.models import OfferContract
from clients.models import Client
from leads.models import Lead
from neutron.controllers.aggregation_controller import BaseLeadFilterController
from neutron.controllers.csv_controller import GenerateCSVController


class BillingBaseController(BaseLeadFilterController):
    def __init__(self, start_date=None, end_date=None, get_leads=False):
        super(BillingBaseController, self).__init__(start_date, end_date)
        self.get_leads = get_leads
        self.leads = Lead.objects.none()
        if self.get_leads:
            self.leads = Lead.objects.filter(
                created_at__range=(self.start_date, self.end_date)).select_related(
                'campaign__contract__client',
                'offer__product__product_group__brand',
                'offer__product__product_group__campus',
                'offer__contract__parent__client')
        self.invoice_queryset = None
        self.contract_type = None

    def annotations(self, traversal, queryset):
        controller = BillingAggregationController(
            traversal=traversal, start_date=self.start_date, end_date=self.end_date)
        self.totals = controller.aggregate_queryset(queryset=queryset)
        return controller.annotate_queryset(queryset=queryset)


class BillingPartnerClientController(BillingBaseController):
    def __init__(self, *args, **kwargs):
        super(BillingPartnerClientController, self).__init__(*args, **kwargs)
        self.clients = Client.objects.filter(partnercontracts__campaign__lead__created_at__range=(
                self.start_date, self.end_date))
        self.leads = self.leads.filter(campaign__contract__client__in=self.clients)

    def generate_queryset(self):
        traversal = 'partnercontracts__campaign__lead'
        self.clients = self.annotations(traversal, self.clients)


class BillingBuyerClientController(BillingBaseController):
    def __init__(self, *args, **kwargs):
        super(BillingBuyerClientController, self).__init__(*args, **kwargs)
        self.clients = Client.objects.filter(
            buyercontracts__offer_contracts__offer__lead__created_at__range=(self.start_date, self.end_date))
        self.leads = self.leads.filter(offer__contract__parent__client__in=self.clients)

    def generate_queryset(self):
        traversal = 'buyercontracts__offer_contracts__offer__lead'
        self.clients = self.annotations(traversal, self.clients)


class BillingCSVExportController(BillingBaseController):
    def create_csv(self, queryset):
        row_data = self.generate_row_data(queryset)
        filename = '{}_bill'.format(datetime.datetime.now())
        csv_controller = GenerateCSVController(
            headers=billing_constants.bill_header_row, rows=row_data, filename=filename)
        return csv_controller.create_csv()

    def get_unit_price(self, instance):
        if self.contract_type == 'partner':
            revenue = instance.revenue or 0
            sold_count = instance.sold_count or 0
            unit_price = revenue / sold_count if revenue and sold_count else 0
        elif self.contract_type == 'buyer':
            if isinstance(instance, OfferContract):
                unit_price = instance.parent.rpl
            else:
                unit_price = instance.rpl
        else:
            raise NotImplementedError('All controllers below client level must implement a `contract_type`')
        return round(float(unit_price), 2)

    def generate_row_data(self, queryset):
        if queryset:
            row_data = []
            total = 0
            for instance in queryset:
                unit_price = self.get_unit_price(instance)
                sold_leads, sold_total = self.create_row(
                    instance.name, instance.sold_count, unit_price)
                rejected_leads, rejected_total = self.create_row(
                    instance.name, instance.rejected_count, unit_price)
                returned_leads, returned_total = self.create_row(
                    instance.name, instance.returned_count, unit_price)

                row_data.append(sold_leads)
                row_data.append(rejected_leads)
                row_data.append(returned_leads)

                total += (sold_total + rejected_total + returned_total)
            row_data.append(['Totals:', total])
            return row_data

    @staticmethod
    def create_row(name, count, unit_price):
        count = 0 if count is None else count
        total_amount = round(float(count * unit_price), 2)
        row = [name, count, unit_price, total_amount]
        return row, total_amount


class BillingPartnerContractController(BillingCSVExportController):
    def __init__(self, client, *args, **kwargs):
        super(BillingPartnerContractController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = client.partnercontracts.all()
        self.leads = self.leads.filter(campaign__contract__in=self.contracts)
        self.contract_type = 'partner'

    def generate_queryset(self):
        traversal = 'campaign__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.invoice_queryset = self.contracts


class BillingBuyerContractController(BillingCSVExportController):
    def __init__(self, client, *args, **kwargs):
        super(BillingBuyerContractController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = client.buyercontracts.all()
        self.leads = self.leads.filter(offer__contract__parent__in=self.contracts)
        self.contract_type = 'buyer'

    def generate_queryset(self):
        traversal = 'offer_contracts__offer__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.invoice_queryset = self.contracts


class BillingCampaignController(BillingCSVExportController):
    def __init__(self, partner_contract, *args, **kwargs):
        super(BillingCampaignController, self).__init__(*args, **kwargs)
        self.contract = partner_contract
        self.campaigns = partner_contract.campaign_set.all()
        self.leads = self.leads.filter(campaign__in=self.campaigns)
        self.contract_type = 'partner'

    def generate_queryset(self):
        traversal = 'lead'
        self.campaigns = self.annotations(traversal, self.campaigns)
        self.invoice_queryset = self.campaigns


class BillingOfferContractController(BillingCSVExportController):
    def __init__(self, buyer_contract, *args, **kwargs):
        super(BillingOfferContractController, self).__init__(*args, **kwargs)
        self.contract = buyer_contract
        self.offer_contracts = buyer_contract.offer_contracts.all()
        self.leads = self.leads.filter(offer__contract__in=self.offer_contracts)
        self.contract_type = 'buyer'

    def generate_queryset(self):
        traversal = 'offer__lead'
        self.offer_contracts = self.annotations(traversal, self.offer_contracts)
        self.invoice_queryset = self.offer_contracts
