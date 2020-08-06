from django.urls import path
from rest_framework import routers

from buyers.api import viewsets as buyer_views

router = routers.DefaultRouter()

router.register(r'offers', buyer_views.OfferViewSet)
router.register(r'buyers', buyer_views.BuyerContractViewSet)

urlpatterns = [
    path('caps-calendar/buyers/<pk>/', buyer_views.BuyerContractCalendar.as_view()),
    path('bulk-update-buyer-status/', buyer_views.BulkUpdateBuyerContractStatus.as_view())
]
