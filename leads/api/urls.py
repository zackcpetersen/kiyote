from django.urls import path
from leads.api import viewsets as leads_views
from rest_framework import routers

from leads.api import viewsets as lead_views

router = routers.DefaultRouter()

router.register(r'reasons', lead_views.ReasonViewSet)
router.register(r'regex-piece', lead_views.RegexPieceViewSet)
router.register(r'reason-mapping', lead_views.ReasonMappingViewSet)
router.register(r'leads', lead_views.LeadListRetrieveUpdateViewSet)


urlpatterns = [
    path('submit/', leads_views.SubmissionView.as_view()),
]
