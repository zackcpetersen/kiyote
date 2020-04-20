from rest_framework import routers

from deliveries.api import viewsets as deliveries_views

router = routers.DefaultRouter()

router.register(r'deliveries', deliveries_views.DeliveriesViewSet)
