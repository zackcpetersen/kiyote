from django.urls import path
from rest_framework import routers

from buyers.api import viewsets as buyer_views

router = routers.DefaultRouter()

router.register(r'offers', buyer_views.OfferViewSet)
router.register(r'offer-contracts', buyer_views.OfferContractViewSet)
router.register(r'buyers', buyer_views.BuyerContractViewSet)
router.register(r'buyer-groups', buyer_views.BuyerGroupViewSet)
router.register(r'portals', buyer_views.PortalViewSet)

urlpatterns = [
    path('caps-calendar/buyers/<pk>/',
         buyer_views.BuyerContractCalendar.as_view()),
    path('caps-calendar/offer-contracts/<pk>/',
         buyer_views.OfferContractCalendar.as_view()),
    path('update-status/buyers/',
         buyer_views.BulkUpdateBuyerContractStatus.as_view()),
    path('archived-contracts/buyers/',
         buyer_views.ArchivedBuyerContracts.as_view()),
    path('schedule-start/buyers/',
         buyer_views.ScheduleBuyerContract.as_view()),
    path('update-status/offers/',
         buyer_views.BulkUpdateOfferContractStatus.as_view()),
    path('archived-contracts/offers/',
         buyer_views.ArchivedOfferContracts.as_view()),
    path('schedule-start/offers/',
         buyer_views.ScheduleOfferContract.as_view()),
    path('fpi-download/',
         buyer_views.FpiDownloadView.as_view()),
    path('response-parsers/buyers/',
         buyer_views.BuyerResponseParserView.as_view()),
    path('preprocessors/buyers/',
         buyer_views.BuyerPreprocessorView.as_view()),
    path('buyer-product-offer-contracts/',
         buyer_views.BuyerProductOfferContract.as_view())
]
