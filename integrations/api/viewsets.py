from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated


from integrations.api import serializers as integration_serializers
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
