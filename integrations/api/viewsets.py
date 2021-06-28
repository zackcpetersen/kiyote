from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


from integrations.api import serializers as integration_serializers
from integrations import exceptions as integration_exceptions
from integrations.forms import ApiIntegrationContractStatusForm, ApiIntegrationContractOrderForm
from integrations import models as api_models


class LeadHoopIntegrationViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = api_models.LeadHoopApiIntegration.objects.all()
    serializer_class = integration_serializers.LeadHoopIntegrationSerializer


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
