import copy
import datetime

from django.db.models import Q
from rest_framework import views, viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from buyers.models import BuyerContract
from caps.controllers import ContractCapsCalendarController
from caps.models import Caps
from contracts.api.serializers import CopyContractRelationSerializer, ContractRelationSerializer, \
    SuppressionUpdateSerializer, VerticalSerializer
from contracts.forms import BulkUpdateSuppressionsForm, ContractRelationCapsForm, CopyBuyerContractSuppressionForm, \
    CopyPartnerContractSuppressionForm, CopyIntegrationContractSuppressionForm
from contracts.models import ContractRelation, Vertical
from integrations.models import ApiIntegrationContract
from partners.models import PartnerContract


class ContractRelationViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create, view, and edit Contract Relations
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = ContractRelation.objects.all()
    serializer_class = ContractRelationSerializer


class ContractRelationCalendar(ContractCapsCalendarController, views.APIView):
    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'contract_relation': pk})
        form = ContractRelationCapsForm(data=data)
        if form.is_valid():
            contract_relation = form.cleaned_data.get('contract_relation')
            caps_pk = contract_relation.caps.pk
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(contract_relation, caps_pk, months, date)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def sold_leads_query(self, months, contract_relation, date):
        day = contract_relation.sold_leads_by_day_queryset(months, date)
        month = contract_relation.sold_leads_by_month_queryset(months, date)

        day_leads_sold = self.queryset_to_dict(day, ['sold_date', 'sold'])
        month_leads_sold = self.queryset_to_dict(month, ['sold_date', 'sold'])

        return day_leads_sold, month_leads_sold


class BulkUpdateSuppressions(views.APIView):
    def post(self, request):
        form = BulkUpdateSuppressionsForm(request.data)
        if form.is_valid():
            existing = form.cleaned_data['existing_relations']
            existing.update(suppressed=form.cleaned_data['suppressed'])
            serializer = SuppressionUpdateSerializer(existing, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CopyContractRelations(views.APIView):
    def copy_relations(self, source, destinations):
        copy_relations = self.NewVsExistingContractRelations()
        for contract in destinations:
            for relation in source.contract_relations.all().distinct():
                buyer_contract = contract if isinstance(contract, BuyerContract) else relation.buyer_contract
                partner_contract = contract if isinstance(contract, PartnerContract) else relation.partner_contract
                integration_contract = contract if isinstance(
                    contract, ApiIntegrationContract) else relation.integration_contract

                contract_relation, created = contract.contract_relations.get_or_create(
                    buyer_contract=buyer_contract,
                    partner_contract=partner_contract,
                    integration_contract=integration_contract,
                    suppressed=relation.suppressed,
                    defaults={'caps': Caps.objects.create()})

                if created:
                    copy_relations.new_relations_created.append(contract_relation)
                    continue
                copy_relations.existing_relations.append(contract_relation)

        return copy_relations

    class NewVsExistingContractRelations:
        # A way to separate new vs existing
        # contract relations from get_or_create
        def __init__(self):
            self.new_relations_created = []
            self.existing_relations = []


class CopyBuyerContractSuppressions(CopyContractRelations):
    def post(self, request):
        form = CopyBuyerContractSuppressionForm(request.data)
        if form.is_valid():
            copied_relations = self.copy_relations(
                form.cleaned_data['source_contract'],
                form.cleaned_data['destination_contracts'])

            serializer = CopyContractRelationSerializer(copied_relations)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CopyPartnerContractSuppressions(CopyContractRelations):
    def post(self, request):
        form = CopyPartnerContractSuppressionForm(request.data)
        if form.is_valid():
            copied_relations = self.copy_relations(
                form.cleaned_data['source_contract'],
                form.cleaned_data['destination_contracts'])

            serializer = CopyContractRelationSerializer(copied_relations)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CopyIntegrationContractSuppressions(CopyContractRelations):
    def post(self, request):
        form = CopyIntegrationContractSuppressionForm(request.data)
        if form.is_valid():
            copied_relations = self.copy_relations(
                form.cleaned_data['source_contract'],
                form.cleaned_data['destination_contracts'])

            serializer = CopyContractRelationSerializer(copied_relations)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class VerticalViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Vertical.objects.all()
    serializer_class = VerticalSerializer
