from django.urls import path
from rest_framework import routers

from contracts.api import viewsets as contract_views

router = routers.DefaultRouter()

router.register(r'contract-relations', contract_views.ContractRelationViewSet)
router.register(r'verticals', contract_views.VerticalViewSet)
router.register(r'tags', contract_views.TagViewSet)

urlpatterns = [
    path('caps-calendar/relations/<pk>/',
         contract_views.ContractRelationCalendar.as_view()),
    path('bulk-update-suppressions/',
         contract_views.BulkUpdateSuppressions.as_view()),
    path('copy-buyer-suppressions/',
         contract_views.CopyBuyerContractSuppressions.as_view()),
    path('copy-partner-suppressions/',
         contract_views.CopyPartnerContractSuppressions.as_view()),
    path('copy-integration-suppressions/',
         contract_views.CopyIntegrationContractSuppressions.as_view()),
    path('watched-contracts/',
         contract_views.WatchedContractsViewSet.as_view()),
    path('vertical-options/', contract_views.VerticalOptionsView.as_view())
]
