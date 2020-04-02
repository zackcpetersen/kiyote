from django.urls import path
from rest_framework import routers

from partners.api import viewsets as partner_views

router = routers.DefaultRouter()

router.register(r'partners', partner_views.PartnerContractViewSet)
router.register(r'campaigns', partner_views.CampaignViewSet)

urlpatterns = [
    path('caps-calendar/partners/', partner_views.PartnerContractCalendar.as_view()),
]
