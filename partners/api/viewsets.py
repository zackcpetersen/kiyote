import copy
import datetime

from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from caps.controllers import ContractCapsCalendarController
from contracts.controllers import ContractUpdateStatusController
from partners.api.serializers import CampaignSerializer, ChannelSerializer, \
    PartnerContractSerializer, PartnerContractUpdateStatusSerializer
from partners.api.serializers import PricingTierGroupSerializer, PricingTierSerializer
from partners.forms import PartnerContractCapsForm, PartnerContractUpdateStatusForm
from partners.models import Campaign, Channel, PartnerContract
from partners.models import PricingTierGroup, \
    PricingTier


class CampaignViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Campaign.objects.all().order_by('-created_at')
    serializer_class = CampaignSerializer


class PartnerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = PartnerContract.objects.all().order_by('-created_at')
    serializer_class = PartnerContractSerializer


class PartnerContractCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'partner_contract': pk})
        form = PartnerContractCapsForm(data=data)
        if form.is_valid():
            partner_contract = form.cleaned_data.get('partner_contract')
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(partner_contract, months, date)
            # need to add contract is_capped on this level - new serializer?
            return Response({"month_caps": serializer.data})

    def sold_leads_query(self, months, partner_contract, date):
        day = PartnerContract.objects.get(
            pk=partner_contract.pk).sold_leads_by_day_queryset(months, date)
        month = PartnerContract.objects.get(
            pk=partner_contract.pk).sold_leads_by_month_queryset(months, date)

        day_leads = self.queryset_to_dict(day, ['sold_date', 'leads'])
        month_leads = self.queryset_to_dict(month, ['sold_date', 'leads'])

        return day_leads, month_leads


class ChannelViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create, view and edit channels
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Channel.objects.all().order_by('name')
    serializer_class = ChannelSerializer


class PricingTierGroupViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create, view and edit Pricing Tier Groups
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = PricingTierGroup.objects.all()
    serializer_class = PricingTierGroupSerializer


class PricingTierViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create, view and edit Pricing Tiers
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = PricingTier.objects.all()
    serializer_class = PricingTierSerializer


class BulkUpdatePartnerContractStatus(views.APIView):
    """
    API Endpoint to update Partner Contract Status
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    def post(self, request):
        form = PartnerContractUpdateStatusForm(request.data)
        if form.is_valid():
            update_controller = ContractUpdateStatusController(form.cleaned_data['status'],
                                                               form.cleaned_data['partner_contracts'],
                                                               PartnerContractUpdateStatusSerializer)
            response_data = update_controller.update_contracts()

            return Response(status=200, data=response_data)
        return Response(status=400, data=form.errors)
