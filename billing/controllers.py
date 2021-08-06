from billing.aggregations import BillingAggregationController
from buyers.models import BuyerContract
from clients.models import Client
from leads.models import Lead
from neutron.controllers.aggregation_controller import BaseLeadFilterController
from partners.models import PartnerContract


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

    def generate_queryset(self):
        traversal = 'campaign__lead'
        self.contracts = self.annotations(traversal, self.contracts)


class BillingBuyerContractController(BillingBaseController):
    def __init__(self, client, *args, **kwargs):
        super(BillingBuyerContractController, self).__init__(*args, **kwargs)
        self.client = client
        self.contracts = client.buyercontracts.all()
        self.leads = self.leads.filter(offer__contract__parent__in=self.contracts)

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


class BillingOfferContractController(BillingBaseController):
    def __init__(self, buyer_contract, *args, **kwargs):
        super(BillingOfferContractController, self).__init__(*args, **kwargs)
        self.contract = buyer_contract
        self.offer_contracts = buyer_contract.offer_contracts.all()
        self.leads = self.leads.filter(offer__contract__in=self.offer_contracts)

    def generate_queryset(self):
        traversal = 'offer__lead'
        self.offer_contracts = self.annotations(traversal, self.offer_contracts)
