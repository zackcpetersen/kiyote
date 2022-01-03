from rest_framework import viewsets

from accounts.permissions import IsAdmin
from deliveries.models import BaseDelivery, BuyerDelivery, IntegrationDelivery
from deliveries.api.serializers import BaseDeliverySerializer, BuyerDeliverySerializer, IntegrationDeliverySerializer


class BaseDeliveriesViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = BaseDelivery.objects.all()
    serializer_class = BaseDeliverySerializer


class BuyerDeliveriesViewSet(viewsets.ModelViewSet):
    """
    API Endpoint for Deliveries
    """
    permission_classes = [IsAdmin]

    queryset = BuyerDelivery.objects.all()
    serializer_class = BuyerDeliverySerializer


class IntegrationDeliveriesViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = IntegrationDelivery.objects.all()
    serializer_class = IntegrationDeliverySerializer
