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
        'buyercontract_set__offer_contracts__form__fields', 'buyercontract_set__channels',
        'buyercontract_set__caps__monthcap_set', 'buyercontract_set__caps__daycap_set',
        'buyercontract_set__form__fields', 'buyercontract_set__deliveries',
        'partnercontract_set__caps__monthcap_set', 'partnercontract_set__caps__daycap_set')
    serializer_class = ClientSerializer
    lookup_field = 'slug'
