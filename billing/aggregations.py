from neutron.controllers.aggregation_controller import BaseAggregationController


class BillingAggregationController(BaseAggregationController):
    def annotate_queryset(self, queryset):
        return queryset.annotate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            revenue=self.revenue)

    def aggregate_queryset(self, queryset):
        return queryset.aggregate(
            lead_count=self.lead_count,
            sold_count=self.sold_count,
            revenue=self.revenue)
