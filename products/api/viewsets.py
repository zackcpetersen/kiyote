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


class BrandLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandLogos to be viewed or edited.
    """
    queryset = BrandLogo.objects.all().order_by('-created_at')
    serializer_class = BrandLogoSerializer


class BrandBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandBanners to be viewed or edited.
    """
    queryset = BrandBanner.objects.all().order_by('-created_at')
    serializer_class = BrandBannerSerializer


class ProductGroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    queryset = ProductGroup.objects.all().order_by('-created_at')
    serializer_class = ProductGroupSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    queryset = Product.objects.all().order_by('-created_at')
    serializer_class = ProductSerializer


class CampusViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Campuses to be viewed or edited.
    """
    queryset = Campus.objects.all().order_by('-created_at')
    serializer_class = CampusSerializer


class CampusLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows CampusLogos to be viewed or edited.
    """
    queryset = CampusLogo.objects.all().order_by('-created_at')
    serializer_class = CampusLogoSerializer


class CampusBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows CampusBanners to be viewed or edited.
    """
    queryset = CampusBanner.objects.all().order_by('-created_at')
    serializer_class = CampusBannerSerializer


class EducationProductViewSet(viewsets.ModelViewSet):
    queryset = EducationProduct.objects.all().order_by('-created_at')
    serializer_class = EducationProductSerializer


class AddressViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Brands to be viewed or edited.
    """
    queryset = Address.objects.all().order_by('-created_at')
    serializer_class = AddressSerializer
