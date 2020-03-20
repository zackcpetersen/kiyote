import calendar
import datetime

from dateutil.relativedelta import relativedelta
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
            self.month = date
            self.limit = limit
            self.day_caps = []
            self.leads = leads
            self.is_capped = is_capped

    # Create day caps of "None" if there is not currently a day cap that exists in the database - ghost object
    class DayCapGeneric:
        def __init__(self, day, limit, leads=None):
            self.day = day
            self.limit = limit
            self.leads = leads

        def __str__(self):
            return '{} - {}'.format(self.date, self.limit)

    def get(self, request):
        form = CapsForm(data=request.GET)
        if form.is_valid():
            buyer_contract = form.cleaned_data.get('buyer_contract')
            serializer = self.generate_caps(buyer_contract)
            return Response({"month_caps": serializer.data})

    def generate_caps(self, buyer_contract, months=6):
        caps = buyer_contract.caps
        new_caps = []
        date_range = self.month_range(months)

        for month, year in date_range.items():
            current = datetime.date(year, month, 1)
            try:
                month_cap = caps.monthcap_set.get(month=current)
                generic_month_cap = self.MonthCapGeneric(date=current,
                                                         limit=month_cap.limit,
                                                         leads=buyer_contract.get_month_cap_leads(month_cap),
                                                         is_capped=buyer_contract.month_cap_is_capped(date=current))
            except MonthCap.DoesNotExist:
                generic_month_cap = self.MonthCapGeneric(date=current, limit=None)
                generic_month_cap.leads = buyer_contract.get_month_cap_leads(generic_month_cap)
                generic_month_cap.is_capped = buyer_contract.month_cap_is_capped(date=current)

            for day in range(1, calendar.monthrange(year, month)[1] + 1):
                date = datetime.date(year, month, day)
                try:
                    day_cap = caps.daycap_set.get(day=date)
                    generic_day_cap = self.DayCapGeneric(day=day_cap.day, limit=day_cap.limit,
                                                         leads=buyer_contract.get_day_cap_leads(day_cap))
                except DayCap.DoesNotExist:
                    generic_day_cap = self.DayCapGeneric(day=date, limit=None)
                    generic_day_cap.leads = buyer_contract.get_day_cap_leads(generic_day_cap)

                generic_month_cap.day_caps.append(generic_day_cap)
            new_caps.append(generic_month_cap)
        serializer = MonthCapGenericSerializer(new_caps, many=True)
        return serializer

    def month_range(self, months):
        # will need to add functionality for months ahead as well!
        result = dict()
        today = datetime.date.today()
        months_lower = today - relativedelta(months=months)
        while months_lower <= today:
            result.update({
                months_lower.month: months_lower.year,
            })
            months_lower += relativedelta(months=1)

        return result
