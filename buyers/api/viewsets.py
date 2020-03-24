import calendar
import datetime

from dateutil.relativedelta import relativedelta
from django.db.models import Count
from django.db.models.functions import TruncDay
from rest_framework import views, viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from buyers.api.serializers import OfferSerializer, BuyerContractSerializer, PartnerSuppressionSerializer
from buyers.models import Offer, BuyerContract
from caps.api.serializers import MonthCapGenericSerializer
from caps.forms import CapsForm
from caps.models import MonthCap, DayCap
from contracts.models import ContractRelation
from leads.models import Lead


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
    # Create month caps of "None" if there is not currently a month cap that exists in the database - ghost object
    class MonthCapGeneric:
        def __init__(self, date, limit, leads=None, is_capped=False):
            self.date = date
            self.limit = limit
            self.day_caps = []
            self.leads = leads
            self.is_capped = is_capped

        def __str__(self):
            return '{} - {}'.format(self.date, self.limit)

    # Create day caps of "None" if there is not currently a day cap that exists in the database - ghost object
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
        caps = buyer_contract.caps
        new_caps = []
        month_range = self.month_range(months)
        all_day_leads = self.leads_query(months, TruncDay)
        all_month_leads = self.leads_query(months, TruncMonth)

        for date in month_range:
            month_leads = all_month_leads.get(date, 0)
            try:
                month_cap = caps.monthcap_set.get(date=date.replace(day=1))
                generic_month_cap = self.MonthCapGeneric(date=date.replace(day=1),
                                                         limit=month_cap.limit,
                                                         leads=month_leads,
                                                         is_capped=buyer_contract.month_cap_is_capped(
                                                             date=date.replace(day=1)))
            except MonthCap.DoesNotExist:
                generic_month_cap = self.MonthCapGeneric(date=date.replace(day=1), limit=None)
                generic_month_cap.leads = month_leads
                generic_month_cap.is_capped = buyer_contract.month_cap_is_capped(date=date.replace(day=1))

            for day in range(1, calendar.monthrange(date.year, date.month)[1] + 1):
                date = datetime.date(date.year, date.month, day)
                day_leads = all_day_leads.get(date, 0)

                try:
                    day_cap = caps.daycap_set.get(date=date)
                    generic_day_cap = self.DayCapGeneric(date=day_cap.date,
                                                         limit=day_cap.limit,
                                                         leads=day_leads,
                                                         is_capped=buyer_contract.day_cap_is_capped(date=date))
                except DayCap.DoesNotExist:
                    generic_day_cap = self.DayCapGeneric(date=date, limit=None)
                    generic_day_cap.leads = day_leads
                    generic_day_cap.is_capped = buyer_contract.day_cap_is_capped(date=date)

                generic_month_cap.day_caps.append(generic_day_cap)
            new_caps.append(generic_month_cap)
        serializer = MonthCapGenericSerializer(new_caps, many=True)
        return serializer

    @staticmethod
    def month_range(months):
        months_lower = datetime.date.today().replace(day=1) - relativedelta(months=months)
        months_upper = datetime.date.today().replace(day=1) + relativedelta(months=months)
        result = list()
        while months_lower <= datetime.date.today().replace(day=1) <= months_upper:
            result.append(months_lower)
            result.append(months_upper)
            months_lower += relativedelta(months=1)
            months_upper -= relativedelta(months=1)

        return sorted(list(set(result)))

    @staticmethod
    def query_range(months):
        date_lower = datetime.date.today().replace(day=1) - relativedelta(months=months)
        leads = Lead.objects.filter(created_at__gte=date_lower).annotate(day=TruncDay('created_at')).values(
            'day').annotate(leads=Count('id')).values('day', 'leads')

        # convert dictionary values to keys
        leads_list = list(map(lambda lead: {lead['day'].date(): lead['leads']}, leads))
        leads_dict = dict()
        for lead in leads_list:
            leads_dict.update(lead)

        return leads_dict
