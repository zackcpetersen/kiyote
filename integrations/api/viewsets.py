from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


from integrations.api import serializers as integration_serializers
from integrations.forms import ApiIntegrationContractForm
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
        form = ApiIntegrationContractForm(request.data)
        if form.is_valid():
            contracts = form.cleaned_data['contracts']
            contracts.update(status=form.cleaned_data['status'])
            serializer = integration_serializers.ApiIntegrationContractSerializer(contracts, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
