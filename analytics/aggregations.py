from django.db.models import Count, Sum, Q
from django.db.models.functions.comparison import NullIf

from neutron.controllers.aggregation_controller import BaseAggregationController


class AnalyticsAggregationController(BaseAggregationController):
    def __init__(self, campaign_traversal=None,
                 offer_contract_traversal=None, **kwargs):
        super(AnalyticsAggregationController, self).__init__(**kwargs)
        traversal = kwargs['traversal']
        margin_filter = Q(**{traversal + '__margin__gt': 0})
        payout_filter = Q(**{traversal + '__payout__gt': 0})

        self.margin = Sum(traversal + '__margin', filter=margin_filter & self.date_filter, distinct=True)
        self.payout = Sum(traversal + '__payout', filter=payout_filter & self.date_filter, distinct=True)
        self.scrub_rate = ((self.lead_count - self.sold_count) / self.lead_count * 100)
        self.margin_percent = (self.margin / self.revenue)

        self.campaign_count = None
        self.offer_contract_count = None

        if campaign_traversal:
            self.campaign_count = NullIf(Count(
                campaign_traversal, filter=self.date_filter, distinct=True), 0)
        if offer_contract_traversal:
            self.offer_contract_count = NullIf(Count(
                offer_contract_traversal, filter=self.date_filter, distinct=True), 0)

    def annotate_queryset(self, queryset):
        if self.campaign_count:
            queryset = queryset.annotate(campaign_count=self.campaign_count)
        if self.offer_contract_count:
            queryset = queryset.annotate(offer_contract_count=self.offer_contract_count)
        return queryset.annotate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            revenue=self.revenue,
            margin=self.margin,
            payout=self.payout,
            scrub_rate=self.scrub_rate,
            margin_percent=self.margin_percent)

    def aggregate_queryset(self, queryset):
        return queryset.aggregate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            revenue=self.revenue,
            margin=self.margin,
            payout=self.payout,
            scrub_rate=self.scrub_rate,
            margin_percent=self.margin_percent)
