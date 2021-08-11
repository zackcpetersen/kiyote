from django.db.models import Count
from django.db.models.functions.comparison import NullIf

from neutron.controllers.aggregation_controller import BaseAggregationController


class BillingAggregationController(BaseAggregationController):
    def __init__(self, **kwargs):
        super(BillingAggregationController, self).__init__(**kwargs)
        traversal = kwargs['traversal']
        self.returned_count = NullIf(Count(traversal + '__data__returned'), 0)
        self.rejected_count = NullIf(Count(traversal + '__data__rejected'), 0)

    def annotate_queryset(self, queryset):
        return queryset.annotate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            rejected_count=self.rejected_count,
            returned_count=self.returned_count,
            revenue=self.revenue)

    def aggregate_queryset(self, queryset):
        return queryset.aggregate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            rejected_count=self.rejected_count,
            returned_count=self.returned_count,
            revenue=self.revenue)
