import copy
import datetime

from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from caps.controllers import ContractCapsCalendarController
from integrations.api import serializers as integration_serializers
from integrations import exceptions as integration_exceptions
from integrations.forms import ApiIntegrationContractCapsForm, ApiIntegrationContractStatusForm, \
    ApiIntegrationContractOrderForm
from integrations import models as api_models
from integrations.response_parsers import INTEGRATION_RESPONSE_PARSERS


class LeadHoopIntegrationViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = api_models.LeadHoopApiIntegration.objects.all()
    serializer_class = integration_serializers.LeadHoopIntegrationSerializer


class LeadCurrentIntegrationViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = api_models.LeadCurrentApiIntegration.objects.all()
    serializer_class = integration_serializers.LeadCurrentIntegrationSerializer


class ApiIntegrationContractViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = api_models.ApiIntegrationContract.objects.all()
    serializer_class = integration_serializers.ApiIntegrationContractSerializer


class ApiIntegrationSearchViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = api_models.IntegrationSearch.objects.all()
    serializer_class = integration_serializers.IntegrationSearchSerializer


class IntegrationContractCalendar(ContractCapsCalendarController, views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'integration_contract': pk})
        form = ApiIntegrationContractCapsForm(data=data)
        if form.is_valid():
            integration_contract = form.cleaned_data.get('integration_contract')
            caps_pk = integration_contract.caps.pk
            date = form.cleaned_data.get('date').replace(day=1) if form.cleaned_data.get(
                'date') else datetime.date.today().replace(day=1)
            months = form.cleaned_data.get('months') if form.cleaned_data.get(
                'months') else 1
            serializer = self.generate_caps(integration_contract, caps_pk, months, date)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def sold_leads_query(self, months, integration_contract, date):
        day = integration_contract.sold_leads_by_day_queryset(months, date)
        month = integration_contract.sold_leads_by_month_queryset(months, date)

        day_leads_sold = self.queryset_to_dict(day, ['sold_date', 'sold'])
        month_leads_sold = self.queryset_to_dict(month, ['sold_date', 'sold'])

        return day_leads_sold, month_leads_sold


class BulkUpdateApiIntegrationContractStatus(views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        form = ApiIntegrationContractStatusForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            contracts.update(status=form.cleaned_data['status'])
            serializer = integration_serializers.ApiIntegrationContractSerializer(contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BulkUpdateApiIntegrationContractOrder(views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        contract_pks = []
        order_values = []
        contracts = []
        for ordering in request.data:
            form = ApiIntegrationContractOrderForm(ordering)
            if form.is_valid():
                contract = form.cleaned_data['contract']
                order = form.cleaned_data['order']
                contract_pks.append(contract.pk)
                order_values.append(order)
                contract.order = order
                contracts.append(contract)
            else:
                return Response(status=400, data=form.errors)

        duplicate_ordered_contracts = api_models.ApiIntegrationContract.objects.exclude(
            pk__in=contract_pks).filter(order__in=order_values)
        if duplicate_ordered_contracts:
            raise integration_exceptions.DuplicateOrderException(
                list(duplicate_ordered_contracts.values('id', 'order')))
        api_models.ApiIntegrationContract.objects.bulk_update(contracts, ['order'])

        serializer = integration_serializers.ApiIntegrationContractSerializer(contracts, many=True)
        return Response(status=200, data=serializer.data)


class IntegrationResponseParserView(views.APIView):
    def get(self, request):
        data = [{'name': parser[1], 'value': parser[0]} for parser in INTEGRATION_RESPONSE_PARSERS]
        return Response(status=200, data=data)
