import copy
import datetime

from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from caps.controllers import ContractCapsCalendarController
from contracts import constants as contract_constants
from partners.api.serializers import CampaignSerializer, ChannelSerializer, \
    PartnerContractSerializer, PartnerContractStatusSerializer
from partners.api.serializers import PricingTierGroupSerializer, PricingTierSerializer, \
    SchedulePartnerContractSerializer, CampaignCodeAlternateIdSerializer
from partners.forms import PartnerContractCapsForm, PartnerContractStatusForm, \
    SchedulePartnerContractForm, AlternateIdStatusForm
from partners.models import Campaign, Channel, PartnerContract
from partners.models import PricingTierGroup, \
    PricingTier


class CampaignViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Campaign.objects.all().order_by('-created_at').select_related('contract__client')
    serializer_class = CampaignSerializer


class PartnerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = PartnerContract.objects.all().select_related('client', 'caps').prefetch_related('caps__daycap_set', 'caps__monthcap_set')
    serializer_class = PartnerContractSerializer


class PartnerContractCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'partner_contract': pk})
        form = PartnerContractCapsForm(data=data)
        if form.is_valid():
            partner_contract = form.cleaned_data.get('partner_contract')
            caps_pk = partner_contract.caps.pk
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(partner_contract, caps_pk, months, date)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def sold_leads_query(self, months, partner_contract, date):
        day = partner_contract.sold_leads_by_day_queryset(months, date)
        month = partner_contract.sold_leads_by_month_queryset(months, date)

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
        form = PartnerContractStatusForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            status = form.cleaned_data['status']
            contracts.update(status=status)
            serializer = PartnerContractStatusSerializer(contracts, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class ArchivedPartnerContracts(views.APIView):
    def get(self, request):
        archived_contracts = PartnerContract.objects.filter(
            status=contract_constants.STATUS_ARCHIVED)

        serializer = PartnerContractStatusSerializer(archived_contracts, many=True)

        return Response(serializer.data)


class SchedulePartnerContract(views.APIView):
    def post(self, request):
        form = SchedulePartnerContractForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            contracts.update(scheduled_start=form.cleaned_data['start'],
                             status=contract_constants.STATUS_PAUSED)
            serializer = SchedulePartnerContractSerializer(contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class UpdateAlternateIdStatus(views.APIView):
    def post(self, request):
        form = AlternateIdStatusForm(request.data)
        if form.is_valid():
            alternate_id = form.cleaned_data['alternate_id']
            enabled = form.cleaned_data['enabled']
            alternate_id.enabled = enabled
            alternate_id.save()
            serializer = CampaignCodeAlternateIdSerializer(alternate_id)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
