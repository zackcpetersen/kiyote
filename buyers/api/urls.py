from django.urls import path
from rest_framework import routers

from buyers.api import viewsets as buyer_views

router = routers.DefaultRouter()

router.register(r'offers', buyer_views.OfferViewSet)
router.register(r'buyers', buyer_views.BuyerContractViewSet)
router.register(r'buyer-groups', buyer_views.BuyerGroupViewSet)

urlpatterns = [
    path('caps-calendar/buyers/<pk>/', buyer_views.BuyerContractCalendar.as_view()),
    path('update-status/buyers/', buyer_views.BulkUpdateBuyerContractStatus.as_view()),
    path('archived-contracts/buyers/', buyer_views.ArchivedBuyerContracts.as_view()),
    path('schedule-start/buyers/', buyer_views.ScheduleBuyerContract.as_view())
]
