from rest_framework import viewsets

from products.api.serializers import *

from products.models import *


class BrandViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Brands to be viewed or edited.
    """
    queryset = Brand.objects.all().order_by('-created_at')
    serializer_class = BrandSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    queryset = Product.objects.all().order_by('-created_at')
    serializer_class = ProductSerializer


class VerticalViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Verticals to be viewed or edited.
    """
    queryset = Vertical.objects.all().order_by('-created_at')
    serializer_class = VerticalSerializer


class VerticalAttributeViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows VerticalAttributes to be viewed or edited.
    """
    queryset = VerticalAttribute.objects.all().order_by('-created_at')
    serializer_class = VerticalAttributeSerializer


class VerticalAttributeContentViewSet(viewsets.ModelViewSet):
    queryset = VerticalAttributeContent.objects.all().order_by('-created_at')
    serializer_class = VerticalAttributeContentSerializer
