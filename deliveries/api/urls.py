from django.urls import path
from rest_framework import routers

from deliveries.api import viewsets as deliveries_views

router = routers.DefaultRouter()

router.register(r'base-deliveries', deliveries_views.BaseDeliveriesViewSet)
router.register(r'buyer-deliveries', deliveries_views.BuyerDeliveriesViewSet)
router.register(r'integration-deliveries', deliveries_views.IntegrationDeliveriesViewSet)

url_patterns = [
    path('delivery-types/', deliveries_views.DeliveryTypeView.as_view()),
]
