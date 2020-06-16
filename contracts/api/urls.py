from django.urls import path
from rest_framework import routers

from contracts.api import viewsets as contract_relation_views

router = routers.DefaultRouter()

router.register(r'contract-relations', contract_relation_views.ContractRelationViewSet)

urlpatterns = [
    path('caps-calendar/relations/<pk>/',
         contract_relation_views.ContractRelationCalendar.as_view()),
]
