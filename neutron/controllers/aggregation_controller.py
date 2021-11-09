from django.db.models import Count, Sum, Q
from django.db.models.functions.comparison import NullIf


class BaseAggregationController:
    def __init__(self, traversal, start_date, end_date):
        # Unpacking as kwargs allows the traversal filter to be passed as a string
        self.date_filter = Q(**{traversal + '__created_at__range': (start_date, end_date)})
        self.sold_filter = Q(**{traversal + '__sold_at__isnull': False})
        self.rev_filter = Q(**{traversal + '__revenue__gt': 0})

        self.lead_count = NullIf(Count(traversal, filter=self.date_filter, distinct=True), 0)
        self.sold_count = NullIf(Count(traversal, filter=self.sold_filter & self.date_filter, distinct=True), 0)
        self.revenue = Sum(traversal + '__revenue', filter=self.rev_filter & self.date_filter, distinct=True)

    def annotate_queryset(self, queryset):
        # returns same queryset as passed in with extra attrs for each query
        raise NotImplementedError('All subclasses must override annotate_queryset()')

    def aggregate_queryset(self, queryset):
        # returns dict with totals of each query
        raise NotImplementedError('All subclasses must override aggregate_queryset()')


class BaseLeadFilterController:
    def __init__(self, start_date=None, end_date=None):
        self.start_date = start_date
        self.end_date = end_date
        self.totals = {}

    def annotations(self, traversal, queryset):
        raise NotImplementedError('All subclasses must override annotations()')

    def generate_queryset(self):
        raise NotImplementedError('All subclasses must override generate_queryset()')


#                                        /\   /\
#                                       //\\_//\\     ____
#                                       \_     _/    /   /
#                                        / * * \    /^^^]
#                                        \_\O/_/    [   ]
#                                         /   \_    [   /
#                                         \     \_  /  /
#                                          [ [ /  \/ _/
#                                         _[ [ \  /_/
