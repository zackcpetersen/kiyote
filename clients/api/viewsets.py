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
                                                                             'buyercontracts__caps__monthcap_set',
                                                                             'buyercontracts__caps__daycap_set',
                                                                             'buyercontracts__channels__buyercontractchannelmixin_set',
                                                                             'buyercontracts__children',
                                                                             'buyercontracts__offer_contracts',
                                                                             'partnercontracts__children',
                                                                             'partnercontracts__tags',
                                                                             'partnercontracts__caps__monthcap_set',
                                                                             'partnercontracts__caps__daycap_set',
                                                                             #'partnercontracts__campaign_set',
                                                                             'apiintegrationcontracts__channels',
                                                                             'apiintegrationcontracts__tags',
                                                                             'apiintegrationcontracts__caps',
                                                                             'apiintegrationcontracts__caps__monthcap_set',
                                                                             'apiintegrationcontracts__caps__daycap_set',
                                                                             'apiintegrationcontracts__apiintegration__leadcurrentapiintegration',
                                                                             )
    serializer_class = ClientSerializer
    lookup_field = 'slug'

