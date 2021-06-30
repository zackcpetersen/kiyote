from django.urls import path
from rest_framework import routers

from integrations.api import viewsets as integration_views

router = routers.DefaultRouter()

router.register(r'api-integrations', integration_views.ApiIntegrationViewSet)
router.register(r'api-integration-contracts', integration_views.ApiIntegrationContractViewSet)
router.register(r'api-integration-searches', integration_views.ApiIntegrationSearchViewSet)
