from django.db.models import Count, Sum, Q
from django.db.models.functions.comparison import NullIf


class AggregationController:
    def __init__(self, traversal, start_date,
                 end_date, campaign_traversal=None,
                 offer_contract_traversal=None):
        # Unpacking as kwargs allows the traversal filter to be passed as a string
        date_filter = Q(**{traversal + '__created_at__range': (start_date, end_date)})
        sold_filter = Q(**{traversal + '__sold_at__isnull': False})
        rev_filter = Q(**{traversal + '__revenue__gt': 0})
        margin_filter = Q(**{traversal + '__margin__gt': 0})
        payout_filter = Q(**{traversal + '__payout__gt': 0})

        self.lead_count = NullIf(Count(traversal, filter=date_filter, distinct=True), 0)
        self.sold_count = NullIf(Count(traversal, filter=sold_filter & date_filter, distinct=True), 0)
        self.revenue = Sum(traversal + '__revenue', filter=rev_filter & date_filter, distinct=True)
        self.margin = Sum(traversal + '__margin', filter=margin_filter & date_filter, distinct=True)
        self.payout = Sum(traversal + '__payout', filter=payout_filter & date_filter, distinct=True)
        self.scrub_rate = ((self.lead_count - self.sold_count) / self.lead_count * 100)
        self.margin_percent = (self.margin / self.revenue)

        self.campaign_count = None
        self.offer_contract_count = None

        if campaign_traversal:
            self.campaign_count = NullIf(Count(
                campaign_traversal, filter=date_filter, distinct=True), 0)
        if offer_contract_traversal:
            self.offer_contract_count = NullIf(Count(
                offer_contract_traversal, filter=date_filter, distinct=True), 0)

    def annotate(self, queryset):
        # returns same queryset as passed in with extra attrs for each query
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

    def aggregate(self, queryset):
        # returns dict with totals of each query
        return queryset.aggregate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            revenue=self.revenue,
            margin=self.margin,
            payout=self.payout,
            scrub_rate=self.scrub_rate,
            margin_percent=self.margin_percent)

#                                        /\   /\
#                                       //\\_//\\     ____
#                                       \_     _/    /   /
#                                        / * * \    /^^^]
#                                        \_\O/_/    [   ]
#                                         /   \_    [   /
#                                         \     \_  /  /
#                                          [ [ /  \/ _/
#                                         _[ [ \  /_/
