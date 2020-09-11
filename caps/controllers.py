import calendar
import datetime

from dateutil.relativedelta import relativedelta

from caps.api.serializers import MonthDayCapGenericSerializer
from caps.models import Caps


class ContractCapsCalendarController:
    class MonthDayCapGeneric:
        def __init__(self, month_range):
            self.month_caps = []
            self.day_caps = []
            self.month_range = month_range

        def __str__(self):
            return 'Cap Range {} - {}'.format(self.month_range[0].strftime('%Y-%m-%d'),
                                              self.month_range[-1].strftime('%Y-%m-%d'))

    # Create caps of "None" if there is not currently a month cap that
    # exists in the database - ghost object
    class CapGeneric:
        def __init__(self, date, limit, sold=None, is_capped=False):
            self.date = date
            self.limit = limit
            self.sold = sold
            self.is_capped = is_capped

        def __str__(self):
            return '{} - {}'.format(self.date, self.limit)

    def generate_caps(self, contract, months, date):
        month_range = self.month_range(months, date)
        day_leads_sold, month_leads_sold = self.sold_leads_query(months, contract, date)
        day_caps, month_caps = self.caps_query(months, contract, date)
        new_caps = self.MonthDayCapGeneric(month_range)

        for date in month_range:
            get_month_leads_sold = month_leads_sold.get(date, 0)
            get_month_caps = month_caps.get(date, None)
            generic_month_cap = self.CapGeneric(
                date=date.replace(day=1),
                limit=get_month_caps,
                sold=get_month_leads_sold,
                is_capped=(
                    get_month_leads_sold >= get_month_caps if get_month_caps
                    else False))
            new_caps.month_caps.append(generic_month_cap)

            for day in range(1, calendar.monthrange(date.year, date.month)[1] + 1):
                date = datetime.date(date.year, date.month, day)
                get_day_leads_sold = day_leads_sold.get(date, 0)
                get_day_caps = day_caps.get(date, None)

                generic_day_cap = self.CapGeneric(
                    date=date,
                    limit=get_day_caps,
                    sold=get_day_leads_sold,
                    is_capped=(
                        get_day_leads_sold >= get_day_caps if get_day_caps else
                        False))
                new_caps.day_caps.append(generic_day_cap)

        serializer = MonthDayCapGenericSerializer(new_caps)
        return serializer

    def caps_query(self, months, contract, date):
        days = Caps.objects.get(pk=contract.caps.pk).caps_count_by_day_queryset(
            months, date)
        months = Caps.objects.get(
            pk=contract.caps.pk).caps_count_by_month_queryset(months, date)

        day_caps = self.queryset_to_dict(days, ['cap_date', 'limit'])
        month_caps = self.queryset_to_dict(months, ['cap_date', 'limit'])

        return day_caps, month_caps

    @staticmethod
    def queryset_to_dict(queryset, keys):
        queryset_dict = dict()
        try:
            # attempt to convert datetime object to date
            queryset_list = list(map(
                lambda cap: {cap[keys[0]].date(): cap[keys[1]]}, queryset))
        except AttributeError:
            queryset_list = list(map(
                lambda cap: {cap[keys[0]]: cap[keys[1]]}, queryset))
        [queryset_dict.update(i) for i in queryset_list]
        return queryset_dict

    @staticmethod
    def month_range(months, date):
        months_lower = date - relativedelta(months=months)
        months_upper = date + relativedelta(months=months)
        result = list()
        while months_lower <= date <= months_upper:
            result.append(months_lower)
            result.append(months_upper)
            months_lower += relativedelta(months=1)
            months_upper -= relativedelta(months=1)

        return sorted(list(set(result)))

    def sold_leads_query(self, months, buyer_contract, date):
        raise NotImplementedError
