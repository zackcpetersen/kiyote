from rest_framework import viewsets

from caps.api.serializers import CapsSerializer, DayCapSerializer, \
    MonthCapSerializer
from caps.models import Caps, DayCap, MonthCap


class CapsViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new caps
    """
    queryset = Caps.objects.all().prefetch_related('monthcap_set', 'daycap_set')
    serializer_class = CapsSerializer


class DayCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new day caps
    """
    queryset = DayCap.objects.all()
    serializer_class = DayCapSerializer


class MonthCapViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new month caps
    """
    queryset = MonthCap.objects.all()
    serializer_class = MonthCapSerializer
