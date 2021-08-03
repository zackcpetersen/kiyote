from billing.aggregations import BillingAggregationController
from clients.models import Client
from leads.models import Lead
from neutron.controllers.aggregation_controller import BaseLeadFilterController


class BillingBaseController(BaseLeadFilterController):
    def __init__(self, start_date=None, end_date=None):
        super(BillingBaseController, self).__init__(start_date, end_date)

    def annotations(self, traversal, queryset):
        controller = BillingAggregationController(
            traversal=traversal, start_date=self.start_date, end_date=self.end_date)
        return controller.annotate_queryset(queryset=queryset)


class PartnerClientBillingController(BillingBaseController):
    def __init__(self, *args, **kwargs):
        super(PartnerClientBillingController, self).__init__(*args, **kwargs)
        self.clients = Client.objects.filter(partnercontracts__campaign__lead__created_at__range=(
                self.start_date, self.end_date))

    def generate_queryset(self):
        traversal = 'partnercontracts__campaign__lead'
        self.clients = self.annotations(traversal, self.clients)


class BuyerClientBillingController(BillingBaseController):
    def __init__(self, *args, **kwargs):
        super(BuyerClientBillingController, self).__init__(*args, **kwargs)
        self.clients = Client.objects.filter(
            buyercontracts__offer_contracts__offer__lead__created_at__range=(self.start_date, self.end_date))

    def generate_queryset(self):
        traversal = 'buyercontracts__offer_contracts__offer__lead'
        self.clients = self.annotations(traversal, self.clients)
