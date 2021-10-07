from rest_framework import viewsets

from clients.api.serializers import ClientSerializer
from clients.models import Client
from accounts.permissions import IsAdmin


class ClientViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Client.objects.all().order_by('-created_at').prefetch_related('buyercontracts__form',
                                                                             'buyercontracts__caps__daycap_set',
                                                                             'buyercontracts__caps__monthcap_set',
                                                                             'buyercontracts__deliveries',
                                                                             'buyercontracts__children',
                                                                             'buyercontracts__tags__offercontract_set',
                                                                             'buyercontracts__watched_by__client',
                                                                             'buyercontracts__form__apiintegrationcontract',
                                                                             'buyercontracts__channels__buyercontractchannelmixin_set',
                                                                             'buyercontracts__contract_relations__caps',
                                                                             'partnercontracts__children',
                                                                             'partnercontracts__tags',
                                                                             'partnercontracts__caps__daycap_set',
                                                                             'partnercontracts__caps__monthcap_set',
                                                                             'apiintegrationcontracts',
                                                                             'apiintegrationcontracts__form__injected_fields',
                                                                             'apiintegrationcontracts__tags',
                                                                             'apiintegrationcontracts__apiintegration',
                                                                             'apiintegrationcontracts__caps',
                                                                             'apiintegrationcontracts__channels'
                                                                            )
    serializer_class = ClientSerializer
    lookup_field = 'slug'
