from django.urls import path
from rest_framework import routers

from partners.api import viewsets as partner_views

router = routers.DefaultRouter()

router.register(r'campaigns', partner_views.CampaignViewSet)
router.register(r'channels', partner_views.ChannelViewSet)
router.register(r'partners', partner_views.PartnerContractViewSet)
router.register(r'pricing-tier-groups', partner_views.PricingTierGroupViewSet)
router.register(r'pricing-tiers', partner_views.PricingTierViewSet)

urlpatterns = [
    path('caps-calendar/partners/<pk>/', partner_views.PartnerContractCalendar.as_view()),
    path('update-status/partners/', partner_views.BulkUpdatePartnerContractStatus.as_view()),
    path('archived-contracts/partners/', partner_views.ArchivedPartnerContracts.as_view()),
    path('schedule-start/partners/', partner_views.SchedulePartnerContract.as_view()),
    path('update-alternate-id-status/', partner_views.UpdateAlternateIdStatus.as_view()),
    path('campaign-by-partner-contract/', partner_views.CampaignByPartnerContractView.as_view())
]
