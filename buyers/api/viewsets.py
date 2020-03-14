from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from buyers.api.serializers import OfferSerializer, BuyerContractSerializer, PartnerSuppressionSerializer
from buyers.models import Offer, BuyerContract
from contracts.models import ContractRelation


class OfferViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offers to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = Offer.objects.all()
    serializer_class = OfferSerializer


class BuyerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows buyer contracts to be viewed.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = BuyerContract.objects.all()
    serializer_class = BuyerContractSerializer


class PartnerSuppressionViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows partner suppressions to be viewed and edited.
    """
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = ContractRelation.objects.all()
    serializer_class = PartnerSuppressionSerializer

    def get_queryset(self):
        queryset = super(PartnerSuppressionViewSet, self).get_queryset()
        # return queryset.filter(buyer_contract__client__organization=self.request.user.organization)
        return queryset.filter(buyer_contract__client__organization=1)
