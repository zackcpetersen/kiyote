import copy

from django.contrib.sites.shortcuts import get_current_site
from rest_framework import viewsets, views
from rest_framework.response import Response

from products.api.serializers import *
from products.exceptions import BrandNotFoundException, CampusNotFoundException
from products.forms import BrandImageForm, CampusImageForm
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


class BrandLogos(views.APIView):
    @staticmethod
    def get(request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'brand': pk})
        form = BrandImageForm(data=data)
        if form.is_valid():
            brand = form.cleaned_data.get('brand')
            brand_logos = BrandLogo.objects.filter(brand=brand)
            serializer = BrandLogoSerializer(brand_logos, many=True)
            return Response(serializer.data)
        raise BrandNotFoundException(pk)


class BrandBanners(views.APIView):
    @staticmethod
    def get(request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'brand': pk})
        form = BrandImageForm(data=data)
        if form.is_valid():
            brand = form.cleaned_data.get('brand')
            brand_banners = BrandBanner.objects.filter(brand=brand)
            serializer = BrandBannerSerializer(brand_banners, many=True)
            return Response(serializer.data)
        raise BrandNotFoundException(pk)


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


class CampusLogos(views.APIView):
    @staticmethod
    def get(request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'campus': pk})
        form = CampusImageForm(data=data)
        if form.is_valid():
            campus = form.cleaned_data.get('campus')
            campus_logos = CampusLogo.objects.filter(campus=campus)
            # current_site = get_current_site(request)
            # for campus_logo in campus_logos:
            #     campus_logo_url = copy.copy(campus_logo.image.url)
            #     campus_logo.image.url = '{}{}'.format(current_site,
            #                                           campus_logo_url)
            #     campus_logo.image.save()
            serializer = CampusLogoSerializer(campus_logos, many=True)
            return Response(serializer.data)
        raise CampusNotFoundException(pk)


class CampusBanners(views.APIView):
    @staticmethod
    def get(request, pk):
        data = copy.deepcopy(request.GET)
        data.update({'campus': pk})
        form = CampusImageForm(data=data)
        if form.is_valid():
            campus = form.cleaned_data.get('campus')
            campus_banners = CampusBanner.objects.filter(campus=campus)
            serializer = CampusBannerSerializer(campus_banners, many=True)
            return Response(serializer.data)
        raise CampusNotFoundException(pk)


class EducationProductViewSet(viewsets.ModelViewSet):
    queryset = EducationProduct.objects.all().order_by('-created_at')
    serializer_class = EducationProductSerializer
