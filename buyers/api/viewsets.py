import copy
import datetime

from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from buyers.api.serializers import OfferSerializer, BuyerContractSerializer, BuyerContractUpdateStatusSerializer
from buyers.forms import BuyerContractCapsForm, BuyerContractUpdateStatusForm
from buyers.models import Offer, BuyerContract
from caps.controllers import ContractCapsCalendarController
from contracts.controllers import ContractUpdateStatusController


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


class BuyerContractCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'buyer_contract': pk})
        form = BuyerContractCapsForm(data=data)
        if form.is_valid():
            buyer_contract = form.cleaned_data.get('buyer_contract')
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(buyer_contract, months, date)
            # need to add contract is_capped on this level - new serializer?
            return Response({"month_caps": serializer.data})

    def sold_leads_query(self, months, buyer_contract, date):
        day = BuyerContract.objects.get(
            pk=buyer_contract.pk).sold_leads_by_day_queryset(months, date)
        month = BuyerContract.objects.get(
            pk=buyer_contract.pk).sold_leads_by_month_queryset(months, date)

        day_leads = self.queryset_to_dict(day, ['sold_date', 'leads'])
        month_leads = self.queryset_to_dict(month, ['sold_date', 'leads'])

        return day_leads, month_leads


class BulkUpdateBuyerContractStatus(views.APIView):
    """
    API Endpoint to update Buyer Contract Status
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    def post(self, request):
        form = BuyerContractUpdateStatusForm(request.data)
        if form.is_valid():
            update_controller = ContractUpdateStatusController(form.cleaned_data['status'],
                                                               form.cleaned_data['buyer_contracts'],
                                                               BuyerContractUpdateStatusSerializer)
            response_data = update_controller.update_contracts()

            return Response(status=200, data=response_data)
        return Response(status=400, data=form.errors)
