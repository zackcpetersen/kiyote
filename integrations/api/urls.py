from django.urls import path
from rest_framework import routers

from integrations.api import viewsets as integration_views

router = routers.DefaultRouter()

router.register(r'leadhoop-integrations', integration_views.LeadHoopIntegrationViewSet)
router.register(r'leadcurrent-integrations', integration_views.LeadCurrentIntegrationViewSet)
router.register(r'api-integration-contracts', integration_views.ApiIntegrationContractViewSet)
router.register(r'api-integration-searches', integration_views.ApiIntegrationSearchViewSet)

url_patterns = [
    path('update-status/api-integration-contracts/',
         integration_views.BulkUpdateApiIntegrationContractStatus.as_view()),
    path('update-order/api-integration-contracts/',
         integration_views.BulkUpdateApiIntegrationContractOrder.as_view()),
    path('caps-calendar/integrations/<pk>/',
         integration_views.IntegrationContractCalendar.as_view()),
    path('response-parsers/integrations/',
         integration_views.IntegrationResponseParserView.as_view())
]
