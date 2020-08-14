import copy
import datetime

from rest_framework import views, viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from caps.controllers import ContractCapsCalendarController
from contracts.api.serializers import CopyContractRelationSerializer, ContractRelationSerializer, \
    SuppressionUpdateSerializer
from contracts.forms import BulkUpdateSuppressionsForm, ContractRelationCapsForm, CopyBuyerContractSuppressionForm
from contracts.models import ContractRelation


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
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(contract_relation, months, date)
            # need to add contract is_capped on this level - new serializer?
            return Response({"month_caps": serializer.data})

    def sold_leads_query(self, months, contract_relation, date):
        day = ContractRelation.objects.get(
            pk=contract_relation.pk).sold_leads_by_day_queryset(months, date)
        month = ContractRelation.objects.get(
            pk=contract_relation.pk).sold_leads_by_month_queryset(months, date)

        day_leads = self.queryset_to_dict(day, ['sold_date', 'leads'])
        month_leads = self.queryset_to_dict(month, ['sold_date', 'leads'])

        return day_leads, month_leads


class BulkUpdateSuppressions(views.APIView):
    def post(self, request):
        form = BulkUpdateSuppressionsForm(request.data)
        if form.is_valid():
            contract_relations = []
            for buyer in form.cleaned_data['buyer_contracts']:
                for partner in form.cleaned_data['partner_contracts']:
                    relation = ContractRelation.objects.get_or_create(
                        buyer_contract=buyer, partner_contract=partner)[0]
                    relation.suppressed = form.cleaned_data['suppressed']
                    relation.save()
                    contract_relations.append(relation)
            serializer = SuppressionUpdateSerializer(contract_relations, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CopyContractSuppressions(views.APIView):
    def post(self, request):
        form = CopyBuyerContractSuppressionForm(request.data)
        if form.is_valid():
            copy_relations = self.CopyContractRelations()
            for buyer_contract in form.cleaned_data['destination_contracts']:
                for relation in form.cleaned_data['source_contract'].partner_contract_relations.all():
                    contract_relation = buyer_contract.partner_contract_relations.get_or_create(
                        buyer_contract=buyer_contract,
                        partner_contract=relation.partner_contract,
                        suppressed=relation.suppressed)

                    # Second item in get_or_create tuple says whether a new contract_relation
                    # was created or if it already exists
                    if contract_relation[1]:
                        copy_relations.new_relations_created.append(contract_relation[0])
                        continue
                    copy_relations.existing_relations.append(contract_relation[0])

            serializer = CopyContractRelationSerializer(copy_relations)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    class CopyContractRelations:
        # Exists as a clean way to separate contract relations that have been
        # created vs ones that already exists
        def __init__(self):
            self.new_relations_created = []
            self.existing_relations = []
