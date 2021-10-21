from rest_framework import viewsets

from clients.api.serializers import ClientSerializer
from clients.models import Client
from accounts.permissions import IsAdmin


class ClientViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Client.objects.all().order_by('-created_at').prefetch_related('buyercontracts__tags',
                                                                             'buyercontracts__watched_by__client',
                                                                             'buyercontracts__channels__buyercontractchannelmixin_set',
                                                                             'partnercontracts__children',
                                                                             'partnercontracts__tags',
                                                                             'apiintegrationcontracts__channels',
                                                                             'apiintegrationcontracts__tags',
                                                                             'apiintegrationcontracts__caps'
                                                                             )
    serializer_class = ClientSerializer
    lookup_field = 'slug'

