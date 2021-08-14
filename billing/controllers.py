import datetime

from django.db.models import Sum

from billing.aggregations import BillingAggregationController
from billing import constants as billing_constants
from billing import models as billing_models
from buyers.models import OfferContract
from clients.models import Client
from leads.models import Lead
from neutron.controllers.aggregation_controller import BaseLeadFilterController
from neutron.controllers.csv_controller import GenerateCSVController


class BillingBaseController(BaseLeadFilterController):
    def __init__(self, start_date=None, end_date=None, get_leads=False, user=None):
        super(BillingBaseController, self).__init__(start_date, end_date)
        self.user = user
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


class BillingPartnerContractController(BillingBaseController):
    def __init__(self, client, *args, **kwargs):
        super(BillingPartnerContractController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = client.partnercontracts.all()
        self.leads = self.leads.filter(campaign__contract__in=self.contracts)
        self.existing_invoices = billing_models.Payable.objects.filter(
            billing_month__range=(self.start_date, self.end_date),
            contracts__in=self.contracts)

    def generate_queryset(self):
        traversal = 'campaign__lead'
        self.contracts = self.annotations(traversal, self.contracts)


class BillingBuyerContractController(BillingBaseController):
    def __init__(self, client, *args, **kwargs):
        super(BillingBuyerContractController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = client.buyercontracts.all()
        self.leads = self.leads.filter(offer__contract__parent__in=self.contracts)
        self.existing_invoices = billing_models.Receivable.objects.filter(
            billing_month__range=(self.start_date, self.end_date),
            contracts__in=self.contracts)

    def generate_queryset(self):
        traversal = 'offer_contracts__offer__lead'
        self.contracts = self.annotations(traversal, self.contracts)


class BillingCampaignController(BillingBaseController):
    def __init__(self, partner_contract, *args, **kwargs):
        super(BillingCampaignController, self).__init__(*args, **kwargs)
        self.contract = partner_contract
        self.campaigns = partner_contract.campaign_set.all()
        self.leads = self.leads.filter(campaign__in=self.campaigns)

    def generate_queryset(self):
        traversal = 'lead'
        self.campaigns = self.annotations(traversal, self.campaigns)
        self.invoice_queryset = self.campaigns


class BillingOfferContractController(BillingBaseController):
    def __init__(self, buyer_contract, *args, **kwargs):
        super(BillingOfferContractController, self).__init__(*args, **kwargs)
        self.contract = buyer_contract
        self.offer_contracts = buyer_contract.offer_contracts.all()
        self.leads = self.leads.filter(offer__contract__in=self.offer_contracts)

    def generate_queryset(self):
        traversal = 'offer__lead'
        self.offer_contracts = self.annotations(traversal, self.offer_contracts)
        self.invoice_queryset = self.offer_contracts


class BillingCSVExportController(BillingBaseController):
    def __init__(self, **kwargs):
        super(BillingCSVExportController, self).__init__(**kwargs)
        # Will be either Payable/PayableLineItem or Receivable/ReceivableLineItem -- see `def create_bill_model()`
        self.model_base = None
        self.draft_invoices = None
        self.invoice_object = None
        self.line_item_model = None

    def create_csv(self, queryset):
        rows = self.generate_row_data(queryset)
        filename = '{}_bill'.format(datetime.datetime.now())
        csv_controller = GenerateCSVController(
            headers=billing_constants.bill_header_row, rows=rows, filename=filename)
        return csv_controller.create_csv()

    def get_unit_price(self, instance):
        if self.model_base is billing_models.Payable:
            revenue = instance.revenue or 0
            sold_count = instance.sold_count or 0
            unit_price = revenue / sold_count if revenue and sold_count else 0
        elif self.model_base is billing_models.Receivable:
            if isinstance(instance, OfferContract):
                unit_price = instance.parent.rpl
            else:
                unit_price = instance.rpl
        else:
            raise NotImplementedError('All integration_controllers below Client '
                                      'level must implement a `self.model_base`')
        return round(float(unit_price), 2)

    def create_bill_model(self, queryset):
        # TODO how to check for already existing models here?
        self.invoice_object = self.model_base.objects.create(billing_month=self.start_date)
        self.invoice_object.contracts.add(*queryset)
        self.invoice_object.generator = self.user
        self.invoice_object.save()

    def get_line_item_model(self):
        if isinstance(self.invoice_object, billing_models.Payable):
            self.line_item_model = billing_models.PayableLineItem
        else:
            self.line_item_model = billing_models.ReceivableLineItem

    def generate_row_data(self, queryset):
        self.create_bill_model(queryset)
        self.get_line_item_model()
        for instance in queryset:
            self.create_line_item(instance, instance.sold_count, billing_constants.TYPE_SOLD)
            self.create_line_item(instance, instance.rejected_count, billing_constants.TYPE_REJECTED)
            self.create_line_item(instance, instance.returned_count, billing_constants.TYPE_RETURNED)
        rows = list(self.invoice_object.items.filter(quantity__gt=0).values_list(
            'contract_name', 'quantity', 'label', 'amount'))
        bill_total = self.invoice_object.items.aggregate(total=Sum('amount'))
        rows.append(['total', bill_total['total']])
        return rows

    def create_line_item(self, instance, count, line_item_type):
        unit_price = self.get_unit_price(instance)
        count = count if count else 0
        total_amount = round(float(count * unit_price), 2)
        if line_item_type is not billing_constants.TYPE_SOLD:
            total_amount *= -1
        self.line_item_model.objects.create(
            contract_name=instance.name,
            invoice=self.invoice_object,
            quantity=count,
            price=unit_price,
            amount=total_amount,
            label=line_item_type)


class BillingPartnerContractExportController(BillingCSVExportController):
    def __init__(self, contracts, **kwargs):
        super(BillingPartnerContractExportController, self).__init__(**kwargs)
        self.contracts = contracts
        self.leads = self.leads.filter(campaign__contract__in=self.contracts)
        self.model_base = billing_models.Payable

    def generate_queryset(self):
        traversal = 'campaign__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.invoice_queryset = self.contracts


class BillingBuyerContractExportController(BillingCSVExportController):
    def __init__(self, contracts, **kwargs):
        super(BillingBuyerContractExportController, self).__init__(**kwargs)
        self.contracts = contracts
        self.leads = self.leads.filter(offer__contract__parent__in=self.contracts)
        self.model_base = billing_models.Receivable

    def generate_queryset(self):
        traversal = 'offer_contracts__offer__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.invoice_queryset = self.contracts
