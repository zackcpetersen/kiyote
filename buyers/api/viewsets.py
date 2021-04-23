import copy
import datetime

from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from buyers.api.serializers import BuyerContractSerializer, \
    BuyerContractStatusSerializer, BuyerGroupSerializer, OfferSerializer, \
    OfferContractSerializer, OfferContractStatusSerializer, OfferUrlSerializer
from buyers.forms import BuyerContractCapsForm, ScheduleBuyerContractForm, \
    BuyerContractStatusForm, OfferContractCapsForm, OfferContractStatusForm, \
    ScheduleOfferContractForm
from buyers.models import BuyerContract, BuyerGroup, Offer, OfferUrl, \
    OfferContract
from caps.controllers import ContractCapsCalendarController
from contracts import constants as contract_constants


class OfferViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offers to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Offer.objects.all()
    serializer_class = OfferSerializer


class OfferUrlViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offer urls to be viewed
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = OfferUrl.objects.all()
    serializer_class = OfferUrlSerializer


class OfferContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offer contracts to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = OfferContract.objects.all()
    serializer_class = OfferContractSerializer


class BuyerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows buyer contracts to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = BuyerContract.objects.all()
    serializer_class = BuyerContractSerializer


class BuyerGroupViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = BuyerGroup.objects.all()
    serializer_class = BuyerGroupSerializer


class BuyerContractCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'buyer_contract': pk})
        form = BuyerContractCapsForm(data=data)
        if form.is_valid():
            buyer_contract = form.cleaned_data.get('buyer_contract')
            caps_pk = buyer_contract.caps.pk
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(buyer_contract, caps_pk, months, date)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def sold_leads_query(self, months, buyer_contract, date):
        day = buyer_contract.sold_leads_by_day_queryset(months, date)
        month = buyer_contract.sold_leads_by_month_queryset(months, date)

        day_leads_sold = self.queryset_to_dict(day, ['sold_date', 'sold'])
        month_leads_sold = self.queryset_to_dict(month, ['sold_date', 'sold'])

        return day_leads_sold, month_leads_sold


class OfferContractCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'offer_contract': pk})
        form = OfferContractCapsForm(data=data)
        if form.is_valid():
            offer_contract = form.cleaned_data['offer_contract']
            caps_pk = offer_contract.caps.pk
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(offer_contract, caps_pk, months, date)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def sold_leads_query(self, months, offer_contract, date):
        day = offer_contract.sold_leads_by_day_queryset(months, date)
        month = offer_contract.sold_leads_by_month_queryset(months, date)

        day_leads = self.queryset_to_dict(day, ['sold_date', 'sold'])
        month_leads = self.queryset_to_dict(month, ['sold_date', 'sold'])

        return day_leads, month_leads

class BulkUpdateBuyerContractStatus(views.APIView):
    """
    API Endpoint to update Buyer Contract Status
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]

    def post(self, request):
        form = BuyerContractStatusForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            status = form.cleaned_data['status']
            contracts.update(status=status)
            serializer = BuyerContractStatusSerializer(contracts, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ArchivedBuyerContracts(views.APIView):
    def get(self, request):
        archived_contracts = BuyerContract.objects.filter(
            status=contract_constants.STATUS_ARCHIVED)

        serializer = BuyerContractStatusSerializer(archived_contracts,
                                                   many=True)

        return Response(status=200, data=serializer.data)


class ScheduleBuyerContract(views.APIView):
    def post(self, request):
        form = ScheduleBuyerContractForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            contracts.update(scheduled_start=form.cleaned_data['start'],
                             status=contract_constants.STATUS_PAUSED)
            serializer = BuyerContractStatusSerializer(contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BulkUpdateOfferContractStatus(views.APIView):
    """
    API Endpoint to update Offer Contract Status
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]

    def post(self, request):
        form = OfferContractStatusForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            status = form.cleaned_data['status']
            contracts.update(status=status)
            serializer = OfferContractStatusSerializer(contracts, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ArchivedOfferContracts(views.APIView):
    def get(self, request):
        archived_contracts = OfferContract.objects.filter(
            status=contract_constants.STATUS_ARCHIVED)

        serializer = OfferContractStatusSerializer(archived_contracts,
                                                   many=True)

        return Response(status=200, data=serializer.data)


class ScheduleOfferContract(views.APIView):
    def post(self, request):
        form = ScheduleOfferContractForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            contracts.update(scheduled_start=form.cleaned_data['start'],
                             status=contract_constants.STATUS_PAUSED)
            serializer = OfferContractStatusSerializer(contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
