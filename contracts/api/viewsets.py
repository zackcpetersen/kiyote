import copy
import datetime

from rest_framework import views, viewsets
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from buyers.models import BuyerContract
from caps.controllers import ContractCapsCalendarController
from caps.models import Caps
from contracts.api.serializers import CopyContractRelationSerializer, ContractRelationSerializer, \
    SuppressionUpdateSerializer, VerticalSerializer, TagSerializer, WatchedContractsSerializer
from contracts import constants as contract_constants
from contracts.forms import BulkUpdateSuppressionsForm, ContractRelationCapsForm, CopyBuyerContractSuppressionForm, \
    CopyPartnerContractSuppressionForm, CopyIntegrationContractSuppressionForm, WatchedContractsForm
from contracts.models import ContractRelation, Vertical, Tag
from integrations.models import ApiIntegrationContract
from neutron.views import ConstantsApiView
from partners.models import PartnerContract


class ContractRelationViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create, view, and edit Contract Relations
    """
    permission_classes = [IsAdmin]

    queryset = ContractRelation.objects.all()
    serializer_class = ContractRelationSerializer


class ContractRelationCalendar(ContractCapsCalendarController, views.APIView):
    permission_classes = [IsAdmin]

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
    permission_classes = [IsAdmin]

    def post(self, request):
        form = BulkUpdateSuppressionsForm(request.data)
        if form.is_valid():
            existing = form.cleaned_data['existing_relations']
            existing.update(suppressed=form.cleaned_data['suppressed'])
            serializer = SuppressionUpdateSerializer(existing, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CopyContractRelations(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request, contract_form):
        form = contract_form(request.data)
        if form.is_valid():
            copied_relations = self.copy_relations(
                form.cleaned_data['source_contract'],
                form.cleaned_data['destination_contracts'])

            serializer = CopyContractRelationSerializer(copied_relations)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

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
    permission_classes = [IsAdmin]

    def post(self, request, *args):
        contract_form = CopyBuyerContractSuppressionForm
        return super(CopyBuyerContractSuppressions, self).post(request, contract_form)


class CopyPartnerContractSuppressions(CopyContractRelations):
    permission_classes = [IsAdmin]

    def post(self, request, *args):
        contract_form = CopyPartnerContractSuppressionForm
        return super(CopyPartnerContractSuppressions, self).post(request, contract_form)


class CopyIntegrationContractSuppressions(CopyContractRelations):
    permission_classes = [IsAdmin]

    def post(self, request, *args):
        form = CopyIntegrationContractSuppressionForm(request.data)
        if form.is_valid():
            copied_relations = self.copy_relations(
                form.cleaned_data['source_contract'],
                form.cleaned_data['destination_contracts'])

            serializer = CopyContractRelationSerializer(copied_relations)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class VerticalViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = Vertical.objects.all()
    serializer_class = VerticalSerializer


class TagViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class WatchedContractsViewSet(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        serializer = WatchedContractsSerializer(request.user)
        return Response(status=200, data=serializer.data)

    def post(self, request):
        form = WatchedContractsForm(request.data)
        if form.is_valid():
            request.user.partnercontracts.add(*form.cleaned_data['partnercontracts'])
            request.user.buyercontracts.add(*form.cleaned_data['buyercontracts'])
            request.user.apiintegrationcontracts.add(*form.cleaned_data['apiintegrationcontracts'])
            request.user.offercontracts.add(*form.cleaned_data['offercontracts'])
            serializer = WatchedContractsSerializer(request.user)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def put(self, request):
        form = WatchedContractsForm(request.data)
        if form.is_valid():
            request.user.partnercontracts.remove(*form.cleaned_data['partnercontracts'])
            request.user.buyercontracts.remove(*form.cleaned_data['buyercontracts'])
            request.user.apiintegrationcontracts.remove(*form.cleaned_data['apiintegrationcontracts'])
            request.user.offercontracts.remove(*form.cleaned_data['offercontracts'])
            serializer = WatchedContractsSerializer(request.user)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class VerticalOptionsView(ConstantsApiView):
    def get(self, request):
        return self.format_constants(contract_constants.VERTICAL_CHOICES)
