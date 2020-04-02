from rest_framework import viewsets

from caps.api.serializers import CapsSerializer, DayCapSerializer, \
    MonthCapSerializer
from caps.models import Caps, DayCap, MonthCap


class CapsViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    queryset = Caps.objects.all()
    serializer_class = CapsSerializer


class DayCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    queryset = DayCap.objects.all()
    serializer_class = DayCapSerializer


class MonthCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    queryset = MonthCap.objects.all()
    serializer_class = MonthCapSerializer
