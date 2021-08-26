from rest_framework import viewsets, views
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from products.api.serializers import *
from products.models.core_models import *
from products.models.education_models import *
from search import constants as search_constants


class BrandViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Brands to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Brand.objects.all().order_by('-created_at')
    serializer_class = BrandSerializer


class BrandLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandLogos to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = BrandLogo.objects.all().order_by('-created_at')
    serializer_class = BrandLogoSerializer


class BrandBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandBanners to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = BrandBanner.objects.all().order_by('-created_at')
    serializer_class = BrandBannerSerializer


class ProductGroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = ProductGroup.objects.all().order_by('-created_at').select_related('brand')
    serializer_class = ProductGroupSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Product.objects.all().order_by('-created_at').select_related(
        'product_group__brand', 'product_group__campus')
    serializer_class = ProductSerializer


class CampusViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Campuses to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = Campus.objects.all().order_by('-created_at').select_related('brand')
    serializer_class = CampusSerializer


class ProductGroupLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows ProductGroupLogos to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = ProductGroupLogo.objects.all().order_by('-created_at')
    serializer_class = ProductGroupLogoSerializer


class ProductGroupBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows ProductGroupBanners to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = ProductGroupBanner.objects.all().order_by('-created_at')
    serializer_class = ProductGroupBannerSerializer


class EducationProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = EducationProduct.objects.all().order_by('-created_at')
    serializer_class = EducationProductSerializer


class AreaOfInterestView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        data = {val: key for key, val in search_constants.AREAS_OF_INTEREST}
        return Response(status=200, data=data)


class DegreeLevelView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        data = {val: key for key, val in search_constants.DEGREE_LEVEL}
        return Response(status=200, data=data)
