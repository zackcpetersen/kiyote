from django.urls import path
from leads.api import viewsets as leads_views
from rest_framework import routers

from leads.api import viewsets as lead_views

router = routers.DefaultRouter()

router.register(r'reasons', lead_views.ReasonViewSet)
router.register(r'regex_pieces', lead_views.RegexPiecesViewSet)
router.register(r'transaction_reason_mapping', lead_views.TransactionReasonMappingViewSet)


urlpatterns = [
    path('submit/', leads_views.SubmissionView.as_view()),
]
