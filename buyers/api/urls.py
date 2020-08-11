from django.urls import path
from rest_framework import routers

from buyers.api import viewsets as buyer_views

router = routers.DefaultRouter()

router.register(r'offers', buyer_views.OfferViewSet)
router.register(r'buyers', buyer_views.BuyerContractViewSet)

urlpatterns = [
    path('caps-calendar/buyers/<pk>/', buyer_views.BuyerContractCalendar.as_view()),
    path('update-status/buyers/', buyer_views.BulkUpdateBuyerContractStatus.as_view()),
    path('archived-contracts/buyers/', buyer_views.ArchivedBuyerContracts.as_view()),
    path('delete-fields/buyers/', buyer_views.DeleteBuyerContractFormFields.as_view()),
    path('create-text-fields/buyers/', buyer_views.CreateBuyerContractFormTextFields.as_view()),
    path('create-option-fields/buyers/', buyer_views.CreateBuyerContractFormOptionFields.as_view())
]
