from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from integrations.api import serializers as integration_serializers
from integrations import models as integration_models


class ApiIntegrationViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = integration_models.ApiIntegration.objects.all()
    serializer_class = integration_serializers.ApiIntegrationSerializer


class ApiIntegrationContractViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = integration_models.ApiIntegrationContract.objects.all()
    serializer_class = integration_serializers.ApiIntegrationContractSerializer
