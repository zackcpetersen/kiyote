import calendar
import datetime

from dateutil.relativedelta import relativedelta

from caps.api.serializers import MonthDayCapGenericSerializer
from caps import constants as caps_constants
from caps.models import Caps


class ContractCapsCalendarController:
    class MonthDayCapGeneric:
        def __init__(self, month_range, cap_parent):
            self.month_caps = []
            self.day_caps = []
            self.parent = cap_parent
            self.month_range = month_range

        def __str__(self):
            return 'Cap Range {} - {}'.format(self.month_range[0].strftime('%Y-%m-%d'),
                                              self.month_range[-1].strftime('%Y-%m-%d'))

    # Create caps of "None" if there is not currently a month cap that
    # exists in the database - ghost object
    class CapGeneric:
        def __init__(self, date, limit, sold=None, is_capped=False, cap_id=None):
            self.date = date
            self.limit = limit
            self.sold = sold
            self.is_capped = is_capped
            self.id = cap_id

        def __str__(self):
            return '{} - {}'.format(self.date, self.limit)

    def generate_caps(self, contract, caps_pk, months, date):
        month_range = self.month_range(months, date)
        day_leads_sold, month_leads_sold = self.sold_leads_query(months, contract, date)
        day_caps, month_caps = self.caps_query(months, contract, date)
        new_caps = self.MonthDayCapGeneric(month_range, caps_pk)

        for month_date in month_range:
            month_stats = month_caps.get(month_date, [None, None])
            cap_id = month_stats[0]
            limit = month_stats[1]
            sold_leads = month_leads_sold.get(month_date, 0)

            generic_month_cap = self.CapGeneric(
                cap_id=cap_id,
                date=month_date,
                limit=limit,
                sold=sold_leads,
                is_capped=(sold_leads >= limit if limit else False))
            new_caps.month_caps.append(generic_month_cap)

            for day in range(1, calendar.monthrange(
                    month_date.year, month_date.month)[1] + 1):
                day_date = datetime.date(month_date.year, month_date.month, day)
                day_stats = day_caps.get(day_date, [None, None])
                cap_id = day_stats[0]
                limit = day_stats[1]
                sold_leads = day_leads_sold.get(day_date, 0)

                generic_day_cap = self.CapGeneric(
                    cap_id=cap_id,
                    date=day_date,
                    limit=limit,
                    sold=sold_leads,
                    is_capped=(sold_leads >= limit if limit else False))
                new_caps.day_caps.append(generic_day_cap)

        serializer = MonthDayCapGenericSerializer(new_caps)
        return serializer

    def caps_query(self, months, contract, date):
        days_query = Caps.objects.get(pk=contract.caps.pk).caps_count_by_day_queryset(
            months, date)
        months_query = Caps.objects.get(
            pk=contract.caps.pk).caps_count_by_month_queryset(months, date)

        day_caps = self.queryset_to_dict(days_query, caps_constants.CALENDAR_QUERYSET_KEYS)
        month_caps = self.queryset_to_dict(months_query, caps_constants.CALENDAR_QUERYSET_KEYS)

        return day_caps, month_caps

    @staticmethod
    def queryset_to_dict(queryset, keys):
        if caps_constants.CALENDAR_QUERYSET_KEYS == keys:
            queryset_list = list(map(lambda cap: {
                cap[keys[0]]: [cap[keys[1]], cap[keys[2]]]
            }, queryset))
        else:
            queryset_list = list(map(
                lambda cap: {cap[keys[0]].date(): cap[keys[1]]}, queryset))

        queryset_dict = {}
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
