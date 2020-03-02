from rest_framework import viewsets

from buyers.models import Offer
from buyers.serializers import OfferSerializer


class OfferViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows offers to be viewed.
    """
    queryset = Offer.objects.all()
    serializer_class = OfferSerializer
