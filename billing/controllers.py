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
        self.invoices = billing_models.Payable.objects.filter(
            billing_month__range=(self.start_date, self.end_date),
            contracts__in=self.contracts).distinct()

    def generate_queryset(self):
        traversal = 'campaign__lead'
        self.contracts = self.annotations(traversal, self.contracts)


class BillingBuyerContractController(BillingBaseController):
    def __init__(self, client, *args, **kwargs):
        super(BillingBuyerContractController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = client.buyercontracts.all()
        self.leads = self.leads.filter(offer__contract__parent__in=self.contracts)
        self.invoices = billing_models.Receivable.objects.filter(
            billing_month__range=(self.start_date, self.end_date),
            contracts__in=self.contracts).distinct()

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


class BillingDraftCreationController(BillingBaseController):
    def __init__(self, contracts, **kwargs):
        super(BillingDraftCreationController, self).__init__(**kwargs)
        # Will be either Payable/PayableLineItem or Receivable/ReceivableLineItem -- see `def find_or_create_drafts()`
        self.invoices = []
        self.line_item_model = None

        self.contracts = contracts
        self.invoice_queryset = self.contracts
        self.billing_ids = list(set(self.contracts.values_list('billing_id', flat=True)))

    def find_or_create_drafts(self):
        """
        Sets self.invoices with any matching existing drafts or creates new ones
        """
        for billing_id in self.billing_ids:
            existing = False
            contracts = self.invoice_queryset.filter(billing_id=billing_id)
            matching_invoices = self.model_base.objects.filter(billing_month=self.start_date,
                                                               contracts__in=contracts,
                                                               billing_id=billing_id,
                                                               is_draft=True)
            for invoice in matching_invoices.distinct():
                if list(invoice.contracts.all()) == list(self.invoice_queryset):
                    self.invoices.append(invoice)
                    existing = True
                elif invoice.billing_id == billing_id:
                    self.invoices.append(invoice)
                    existing = True
            if not existing:
                new_invoice = self.model_base.objects.create(billing_month=self.start_date,
                                                             generator=self.user,
                                                             billing_id=billing_id)
                new_invoice.contracts.add(*contracts)
                # new_invoice.contracts.add(*self.contracts)
                self.create_invoice_line_items(new_invoice)
                self.invoices.append(new_invoice)

    def create_invoice_line_items(self, invoice):
        self.get_line_item_model(invoice)
        for instance in self.invoice_queryset:
            if instance.sold_count:
                self.create_line_item(instance, invoice, instance.sold_count, billing_constants.TYPE_SOLD)
            if instance.rejected_count:
                self.create_line_item(instance, invoice, instance.rejected_count, billing_constants.TYPE_REJECTED)
            if instance.returned_count:
                self.create_line_item(instance, invoice, instance.returned_count, billing_constants.TYPE_RETURNED)

    def get_line_item_model(self, model_instance):
        if isinstance(model_instance, billing_models.Payable):
            self.line_item_model = billing_models.PayableLineItem
        else:
            self.line_item_model = billing_models.ReceivableLineItem

    def create_line_item(self, instance, invoice, count, line_item_type):
        unit_price = self.get_unit_price(instance)
        count = count if count else 0
        total_amount = round(float(count * unit_price), 2)
        if line_item_type is not billing_constants.TYPE_SOLD:
            total_amount *= -1
        self.line_item_model.objects.create(
            subject=instance,
            invoice=invoice,
            quantity=count,
            price=unit_price,
            amount=total_amount,
            label=line_item_type)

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


class BillingPartnerContractDraftController(BillingDraftCreationController):
    def __init__(self, **kwargs):
        super(BillingPartnerContractDraftController, self).__init__(**kwargs)
        self.model_base = billing_models.Payable
        self.leads = self.leads.filter(campaign__contract__in=self.contracts)

    def generate_queryset(self):
        traversal = 'campaign__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.invoice_queryset = self.contracts
        self.find_or_create_drafts()


class BillingBuyerContractDraftController(BillingDraftCreationController):
    def __init__(self, **kwargs):
        super(BillingBuyerContractDraftController, self).__init__(**kwargs)
        self.model_base = billing_models.Receivable
        self.leads = self.leads.filter(offer__contract__parent__in=self.contracts)

    def generate_queryset(self):
        traversal = 'offer_contracts__offer__lead'
        self.contracts = self.annotations(traversal, self.contracts)
        self.invoice_queryset = self.contracts
        self.find_or_create_drafts()


class BillingDraftExportController:
    def __init__(self, form_data):
        self.draft = form_data.get('draft')
        self.rows = []

    def create_csv(self):
        filename = '{}_invoice'.format(datetime.datetime.now())

        for row in self.draft.items.filter(quantity__gt=0).values_list('contract_name', 'quantity', 'label', 'amount'):
            self.rows.append(row)
        bill_total = self.draft.items.aggregate(total=Sum('amount'))
        self.rows.append(['total', bill_total.get('total')])

        csv_controller = GenerateCSVController(
            headers=billing_constants.bill_header_row, rows=self.rows, filename=filename)
        return csv_controller.create_csv()
