import calendar
import datetime

from dateutil.relativedelta import relativedelta
from rest_framework import views
from rest_framework import viewsets
from rest_framework.response import Response

from caps.api.serializers import CapsSerializer, DayCapSerializer, MonthCapSerializer, MonthCapGenericSerializer
from caps.forms import CapsForm
from caps.models import Caps, DayCap, MonthCap


class CapsViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    queryset = Caps.objects.all()
    serializer_class = CapsSerializer


class DayCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    queryset = DayCap.objects.all()
    serializer_class = DayCapSerializer


class MonthCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    queryset = MonthCap.objects.all()
    serializer_class = MonthCapSerializer


class ContractCapsViewSet(views.APIView):
    # Create month caps of "None" if there is not currently a month cap that
    # exists in the database - ghost object
    class MonthCapGeneric:
        def __init__(self, date, limit, leads=None, is_capped=False):
            self.date = date
            self.limit = limit
            self.day_caps = []
            self.leads = leads
            self.is_capped = is_capped

        def __str__(self):
            return '{} - {}'.format(self.date, self.limit)

    # Create day caps of "None" if there is not currently a day cap that
    # exists in the database - ghost object
    class DayCapGeneric:
        def __init__(self, date, limit, leads=None, is_capped=False):
            self.date = date
            self.limit = limit
            self.leads = leads
            self.is_capped = is_capped

        def __str__(self):
            return '{} - {}'.format(self.date, self.limit)

    # def get(self, request):
    #     # THIS MAY NEED TO LIVE WITH IT'S RESPECTIVE CONTRACT (BUYER CONTRACT,
    #     # PARTNER CONTRACT, CONTRACT RELATION)
    #     form = CapsForm(data=request.GET)
    #     if form.is_valid():
    #         date = form.cleaned_data.get('date', datetime.date.today().replace(day=1))
    #         months = form.cleaned_data.get('months', 1)
    #         # attempt to fill contract - may not work
    #         contract = form.cleaned_data.get(
    #             'buyer_contract', form.cleaned_data.get(
    #                 'partner_contract', form.cleaned_data.get(
    #                     'contract_relation')))
    #         serializer = self.generate_caps(contract, months, date)
    #         # need to add contract is_capped on this level - new serializer?
    #         return Response({"month_caps": serializer.data})

    def generate_caps(self, contract, months, date):
        month_range = self.month_range(months, date)
        # next two lines may need to live in respective contract folders
        day_leads, month_leads = self.leads_query(months, contract, date)
        day_caps, month_caps = self.caps_query(months, contract, date)
        new_caps = []

        for date in month_range:
            get_month_leads = month_leads.get(date, 0)
            get_month_caps = month_caps.get(date, None)
            try:
                generic_month_cap = self.MonthCapGeneric(
                    date=date.replace(day=1),
                    limit=get_month_caps,
                    leads=get_month_leads,
                    is_capped=(
                        get_month_leads >= get_month_caps if get_month_caps
                        else False))
            except MonthCap.DoesNotExist:
                generic_month_cap = self.MonthCapGeneric(
                    date=date.replace(day=1), limit=None)
                generic_month_cap.leads = get_month_leads
                generic_month_cap.is_capped = (
                    get_month_leads >= get_month_caps if get_month_caps else
                    False)

            for day in range(1, calendar.monthrange(date.year, date.month)[1] + 1):
                date = datetime.date(date.year, date.month, day)
                get_day_leads = day_leads.get(date, 0)
                get_day_caps = day_caps.get(date, None)

                try:
                    generic_day_cap = self.DayCapGeneric(
                        date=date,
                        limit=get_day_caps,
                        leads=get_day_leads,
                        is_capped=(
                            get_day_leads >= get_day_caps if get_day_caps else
                            False))
                except DayCap.DoesNotExist:
                    generic_day_cap = self.DayCapGeneric(date=date, limit=None)
                    generic_day_cap.leads = get_day_leads
                    generic_day_cap.is_capped = (
                        get_day_leads >= get_day_caps if get_day_caps else
                        False)

                generic_month_cap.day_caps.append(generic_day_cap)
            new_caps.append(generic_month_cap)
        serializer = MonthCapGenericSerializer(new_caps, many=True)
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
