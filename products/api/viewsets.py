from rest_framework import viewsets, views
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from neutron.views import ConstantsApiView
from products.api import serializers as product_serializers
from products.constants import education_constants
from products.constants import employment_constants
from products.forms import BannerProductGroupImageBulkDeleteForm
from products.models import core_models
from products.models import education_models
from products.models import employment_models
from search import constants as search_constants


# ---- Generic Views ---- #
class ProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = core_models.Product.objects.all()
    serializer_class = product_serializers.ProductRelatedSerializer


class ProductGroupViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = core_models.ProductGroup.objects.all()
    serializer_class = product_serializers.ProductGroupRelatedSerializer


class BrandViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Brands to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.Brand.objects.all()
    serializer_class = product_serializers.BrandSerializer


class BrandLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandLogos to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.BrandLogo.objects.all()
    serializer_class = product_serializers.BrandLogoSerializer


class BrandBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows BrandBanners to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.BrandBanner.objects.all()
    serializer_class = product_serializers.BrandBannerSerializer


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


class ProductGroupLogoViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows ProductGroupLogos to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.ProductGroupLogo.objects.all()
    serializer_class = product_serializers.ProductGroupLogoSerializer


class ProductGroupBannerViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows ProductGroupBanners to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = core_models.ProductGroupBanner.objects.all()
    serializer_class = product_serializers.ProductGroupBannerSerializer


# ---- Constants Views --- #
class AreaOfInterestView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(education_constants.AREAS_OF_INTEREST)


class DegreeLevelView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(education_constants.DEGREE_LEVEL)


class EducationLevelView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(education_constants.EDUCATION_LEVEL)


class HighSchoolGradYearView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(search_constants.HS_GRAD_YEAR_CHOICES)


class GenderView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(search_constants.GENDER)


class LearningLocationPreferenceView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(education_constants.LEARNING_LOCATION_PREFERENCE)


class StartDateView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(education_constants.START_DATE)


class HowLikelyToEnrollView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(education_constants.HOW_LIKELY_TO_ENROLL)


class WorkTypeView(ConstantsApiView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return self.format_constants(employment_constants.WORK_TYPE_OPTIONS)


# ---- Education ViewSets --- #
class CampusViewSet(viewsets.ModelViewSet):
    """
    API endpoint that allows Campuses to be viewed or edited.
    """
    permission_classes = [IsAdmin]

    queryset = education_models.Campus.objects.all().select_related('brand')
    serializer_class = product_serializers.CampusSerializer


class EducationProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = education_models.EducationProduct.objects.all()
    serializer_class = product_serializers.EducationProductSerializer


# ---- Employment ViewSets ---- #
class EmploymentLocationViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = employment_models.EmploymentLocation.objects.all()
    serializer_class = product_serializers.EmploymentLocationSerializer


class EmploymentProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdmin]

    queryset = employment_models.EmploymentProduct.objects.all()
    serializer_class = product_serializers.EmploymentProductSerializer
