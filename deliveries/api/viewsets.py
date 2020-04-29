from rest_framework import viewsets

from deliveries.models import BuyerDelivery
from deliveries.api.serializers import BuyerDeliverySerializer


class DeliveriesViewSet(viewsets.ModelViewSet):
    """
    API Endpoint for Deliveries
    """
    queryset = BuyerDelivery.objects.all()
    serializer_class = BuyerDeliverySerializer
