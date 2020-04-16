from rest_framework import viewsets

from products.api.serializers import *

from products.models.core_models import *
from products.models.education_models import *


class BrandViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Brands to be viewed or edited.
    """
    queryset = Brand.objects.all().order_by('-created_at')
    serializer_class = BrandSerializer


class CampusViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Brands to be viewed or edited.
    """
    queryset = Campus.objects.all().order_by('-created_at')
    serializer_class = CampusSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    queryset = Product.objects.all().order_by('-created_at')
    serializer_class = ProductSerializer


class EducationProductViewSet(viewsets.ModelViewSet):
    queryset = EducationProduct.objects.all().order_by('-created_at')
    serializer_class = EducationProductSerializer
