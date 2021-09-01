from rest_framework import viewsets

from accounts.permissions import IsAdmin
from organizations.models import Organization, Portal
from organizations.api.serializers import OrganizationSerializer, PortalSerializer


class OrganizationViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows organizations to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Organization.objects.all().order_by('-created_at')
    serializer_class = OrganizationSerializer


class PortalViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows portals to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Portal.objects.all().order_by('-created_at')
    serializer_class = PortalSerializer
