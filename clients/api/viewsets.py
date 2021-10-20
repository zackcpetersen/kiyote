from rest_framework import viewsets

from clients.api.serializers import ClientSerializer
from clients.models import Client
from accounts.permissions import IsAdmin


class ClientViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows users to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    # TODO test prefetch_related() without any params
    queryset = Client.objects.all().order_by('-created_at').prefetch_related('buyercontracts__form__fields',
                                                                             # 'buyercontracts__buyers',
                                                                             'buyercontracts__form__injected_fields',
                                                                             # 'buyercontracts__form__inherited_fields',
                                                                             'buyercontracts__form__additional_form_content',
                                                                             'buyercontracts__caps__daycap_set',
                                                                             'buyercontracts__caps__monthcap_set',
                                                                             'buyercontracts__tags',
                                                                             'buyercontracts__deliveries',
                                                                             'buyercontracts__children',
                                                                             'buyercontracts__offer_contracts',
                                                                             'buyercontracts__offer_contracts__form__fields',
                                                                             'buyercontracts__offer_contracts__form__injected_fields',
                                                                             'buyercontracts__watched_by__client',
                                                                             'buyercontracts__form__apiintegrationcontract',
                                                                             'buyercontracts__channels__buyercontractchannelmixin_set',
                                                                             'buyercontracts__contract_relations__caps',

                                                                             'partnercontracts__children',
                                                                             'partnercontracts__tags',
                                                                             'partnercontracts__caps__daycap_set',
                                                                             'partnercontracts__caps__monthcap_set',


                                                                             'apiintegrationcontracts__form__injected_fields',  # add suppressions
                                                                             'apiintegrationcontracts__form__fields',
                                                                             'apiintegrationcontracts__form__additional_form_content',
                                                                             'apiintegrationcontracts__channels',
                                                                             # 'apiintegrationcontracts__form__suppressions',
                                                                             'apiintegrationcontracts__tags',

                                                                             'apiintegrationcontracts__apiintegration__leadhoopapiintegration',
                                                                             'apiintegrationcontracts__apiintegration__leadcurrentapiintegration',
                                                                             'apiintegrationcontracts__caps',
                                                                             'apiintegrationcontracts__channels'
                                                                            )
    serializer_class = ClientSerializer
    lookup_field = 'slug'
