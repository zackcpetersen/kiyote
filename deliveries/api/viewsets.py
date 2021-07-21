from rest_framework import viewsets

from deliveries.models import BuyerDelivery, IntegrationDelivery
from deliveries.api.serializers import BuyerDeliverySerializer, IntegrationDeliverySerializer


class BuyerDeliveriesViewSet(viewsets.ModelViewSet):
    """
    API Endpoint for Deliveries
    """
    queryset = BuyerDelivery.objects.all()
    serializer_class = BuyerDeliverySerializer


class IntegrationDeliveriesViewSet(viewsets.ModelViewSet):
    queryset = IntegrationDelivery.objects.all()
    serializer_class = IntegrationDeliverySerializer
