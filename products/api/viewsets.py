from rest_framework import viewsets, views
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from products.api import serializers as product_serializers
from products.constants import education_constants
from products.forms import BannerProductGroupImageBulkDeleteForm
from products.models import core_models
from products.models import education_models
from products.models import employment_models


class BrandViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Brands to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.Brand.objects.all().order_by('-created_at')
    serializer_class = product_serializers.BrandSerializer


class BrandLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandLogos to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.BrandLogo.objects.all().order_by('-created_at')
    serializer_class = product_serializers.BrandLogoSerializer


class BrandBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandBanners to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.BrandBanner.objects.all().order_by('-created_at')
    serializer_class = product_serializers.BrandBannerSerializer


class ProductGroupViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.ProductGroup.objects.all().order_by('-created_at').select_related('brand')
    serializer_class = product_serializers.ProductGroupSerializer


class ProductViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Products to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.Product.objects.all().order_by('-created_at').select_related(
        'product_group__brand', 'product_group__campus')
    serializer_class = product_serializers.ProductSerializer


class CampusViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Campuses to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = education_models.Campus.objects.all().order_by('-created_at').select_related('brand')
    serializer_class = product_serializers.CampusSerializer


class ProductGroupLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows ProductGroupLogos to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.ProductGroupLogo.objects.all().order_by('-created_at')
    serializer_class = product_serializers.ProductGroupLogoSerializer


class ProductGroupBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows ProductGroupBanners to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.ProductGroupBanner.objects.all().order_by('-created_at')
    serializer_class = product_serializers.ProductGroupBannerSerializer


class EducationProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = education_models.EducationProduct.objects.all().order_by('-created_at')
    serializer_class = product_serializers.EducationProductSerializer


class AreaOfInterestView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        data = {val: key for key, val in education_constants.AREAS_OF_INTEREST}
        return Response(status=200, data=data)


class DegreeLevelView(views.APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        data = {val: key for key, val in education_constants.DEGREE_LEVEL}
        return Response(status=200, data=data)


class BannerProductGroupImageBulkDeleteView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request):
        form = BannerProductGroupImageBulkDeleteForm(request.data)
        if form.is_valid():
            cleaned_data = form.cleaned_data
            model_keys = {}

            for key in form.cleaned_data.items():
                model_keys[key[0]] = list(key[1].values_list('id', flat=True))
                cleaned_data[key[0]].delete()

            serializer = product_serializers.BannerProductGroupImageBulkDeleteSerializer(
                {
                    'brand_logos': model_keys['brand_logos'],
                    'brand_banners': model_keys['brand_banners'],
                    'product_group_logos': model_keys['product_group_logos'],
                    'product_group_banners': model_keys['product_group_banners']
                }
            )
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class EmploymentProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = employment_models.EmploymentProduct.objects.all().order_by('-created_at')
    serializer_class = product_serializers.EmploymentProductSerializer
