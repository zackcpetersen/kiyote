from django.urls import path
from leads.api import viewsets as leads_views
from rest_framework import routers

from leads.api import viewsets as lead_views

router = routers.DefaultRouter()

router.register(r'reasons', lead_views.ReasonViewSet)
router.register(r'regex-type', lead_views.RegexTypeViewSet)
router.register(r'transaction-reason-mapping', lead_views.TransactionReasonMappingViewSet)


urlpatterns = [
    path('submit/', leads_views.SubmissionView.as_view()),
]
