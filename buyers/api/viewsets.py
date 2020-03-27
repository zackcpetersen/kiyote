import calendar
import datetime

from dateutil.relativedelta import relativedelta
from rest_framework import views, viewsets
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from buyers.api.serializers import OfferSerializer, BuyerContractSerializer, \
    PartnerSuppressionSerializer
from buyers.models import Offer, BuyerContract
from caps.api.serializers import MonthCapGenericSerializer
from caps.forms import CapsForm
from caps.models import Caps, MonthCap, DayCap
from contracts.models import ContractRelation


class OfferViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offers to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Offer.objects.all()
    serializer_class = OfferSerializer


class BuyerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows buyer contracts to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = BuyerContract.objects.all()
    serializer_class = BuyerContractSerializer


class PartnerSuppressionViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows partner suppressions to be viewed and edited.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = ContractRelation.objects.all()
    serializer_class = PartnerSuppressionSerializer

    def get_queryset(self):
        queryset = super(PartnerSuppressionViewSet, self).get_queryset()
        return queryset.filter(buyer_contract__client__organization=1)


class BuyerContractCapsViewSet(views.APIView):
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

    def get(self, request):
        form = CapsForm(data=request.GET)
        if form.is_valid():
            buyer_contract = form.cleaned_data.get('buyer_contract')
            serializer = self.generate_caps(buyer_contract)
            # need to add contract is_capped on this level - new serializer?
            return Response({"month_caps": serializer.data})

    def generate_caps(self, buyer_contract, months=1):
        month_range = self.month_range(months)
        day_leads, month_leads = self.leads_query(months, buyer_contract)
        day_caps, month_caps = self.caps_query(months, buyer_contract)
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

            for day in range(
                    1, calendar.monthrange(date.year, date.month)[1] + 1):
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

    def leads_query(self, months, buyer_contract):
        day = BuyerContract.objects.get(
            pk=buyer_contract.pk).lead_count_by_day(months)
        month = BuyerContract.objects.get(
            pk=buyer_contract.pk).lead_count_by_month(months)

        day_leads = self.queryset_to_dict(day, ['lead_date', 'leads'])
        month_leads = self.queryset_to_dict(month, ['lead_date', 'leads'])

        return day_leads, month_leads

    def caps_query(self, months, buyer_contract):
        days = Caps.objects.get(pk=buyer_contract.caps.pk).caps_count_by_day(
            months)
        months = Caps.objects.get(
            pk=buyer_contract.caps.pk).caps_count_by_month(months)

        day_caps = self.queryset_to_dict(days, ['cap_date', 'limit'])
        month_caps = self.queryset_to_dict(months, ['cap_date', 'limit'])

        return day_caps, month_caps

    @staticmethod
    def queryset_to_dict(queryset, keys):
        try:
            # attempt to convert datetime object to date
            queryset_list = list(map(
                lambda cap: {cap[keys[0]].date(): cap[keys[1]]}, queryset))
        except AttributeError:
            queryset_list = list(map(
                lambda cap: {cap[keys[0]]: cap[keys[1]]}, queryset))
        queryset_dict = dict()
        [queryset_dict.update(i) for i in queryset_list]
        return queryset_dict

    @staticmethod
    def month_range(months):
        today = datetime.date.today().replace(day=1)
        months_lower = today - relativedelta(months=months)
        months_upper = today + relativedelta(months=months)
        result = list()
        while months_lower <= today <= months_upper:
            result.append(months_lower)
            result.append(months_upper)
            months_lower += relativedelta(months=1)
            months_upper -= relativedelta(months=1)

        return sorted(list(set(result)))
