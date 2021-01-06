from rest_framework import serializers

from buyers.models import Offer
from clients.models import Client
from products.models.core_models import *
from products.models.education_models import *


class BrandSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField('get_clients')
    offers = serializers.SerializerMethodField('get_offers')
    products = serializers.SerializerMethodField('get_products')
    campuses = serializers.SerializerMethodField('get_campuses')

    class Meta:
        model = Brand
        fields = '__all__'

    def get_clients(self, brand):
        return Client.objects.filter(
            buyercontract__offer__product__product_group__brand=brand
        ).distinct().values_list('pk', flat=True)

    def get_offers(self, brand):
        return Offer.objects.filter(
            product__product_group__brand=brand
        ).distinct().values_list('pk', flat=True)

    def get_products(self, brand):
        return Product.objects.filter(
            product_group__brand=brand
        ).distinct().values_list('pk', flat=True)

    def get_campuses(self, brand):
        return Campus.objects.filter(
            brand=brand
        ).distinct().values_list('pk', flat=True)


class BrandLogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandLogo
        fields = '__all__'


class BrandBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandBanner
        fields = '__all__'


class ProductGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductGroup
        fields = '__all__'


class ProductSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField('get_clients')
    offers = serializers.SerializerMethodField('get_offers')

    class Meta:
        model = Product
        fields = '__all__'

    def get_clients(self, product):
        return Client.objects.filter(
            buyercontract__offer__product=product
        ).distinct().values_list('pk', flat=True)

    def get_offers(self, product):
        return Offer.objects.filter(
            product=product
        ).distinct().values_list('pk', flat=True)


class CampusSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField('get_clients')
    offers = serializers.SerializerMethodField('get_offers')
    products = serializers.SerializerMethodField('get_products')

    class Meta:
        model = Campus
        fields = '__all__'

    def get_clients(self, campus):
        return Client.objects.filter(
            buyercontract__offer__product__product_group__campus=campus
        ).distinct().values_list('pk', flat=True)

    def get_offers(self, campus):
        return Offer.objects.filter(
            product__product_group__campus=campus
        ).distinct().values_list('pk', flat=True)

    def get_products(self, campus):
        return Product.objects.filter(
            product_group__campus=campus
        ).distinct().values_list('pk', flat=True)


class CampusLogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampusLogo
        fields = '__all__'


class CampusBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampusBanner
        fields = '__all__'


class EducationProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationProduct
        fields = '__all__'
