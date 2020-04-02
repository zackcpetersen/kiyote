from django.urls import path
from contracts.api import viewsets as contract_relation_views

urlpatterns = [
    path('caps-calendar/relations/',
         contract_relation_views.ContractRelationCalendar.as_view()),
]
