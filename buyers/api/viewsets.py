from rest_framework import viewsets

from buyers.models import Offer, BuyerContract
from buyers.api.serializers import OfferSerializer, BuyerContractSerializer


class OfferViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offers to be viewed.
    """
    queryset = Offer.objects.all()
    serializer_class = OfferSerializer


class BuyerContractViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows buyer contracts to be viewed.
    """
    queryset = BuyerContract.objects.all()
    serializer_class = BuyerContractSerializer
