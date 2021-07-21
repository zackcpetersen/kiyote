from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from clients.api.serializers import ClientSerializer
from clients.models import Client


class ClientViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Client.objects.all().order_by('-created_at').prefetch_related(
        'buyercontracts__offer_contracts__form__fields', 'buyercontracts__channels',
        'buyercontracts__caps__monthcap_set', 'buyercontracts__caps__daycap_set',
        'buyercontracts__form__fields', 'buyercontracts__form__additional_form_content',
        'buyercontracts__deliveries', 'partnercontracts__caps__monthcap_set',
        'partnercontracts__caps__daycap_set', 'apiintegrationcontracts__channels')
    serializer_class = ClientSerializer
    lookup_field = 'slug'
