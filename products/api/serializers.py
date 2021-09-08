from rest_framework import serializers

from buyers.models import OfferContract
from clients.models import Client
from products.models.core_models import *
from products.models.education_models import *


class BrandLogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandLogo
        fields = '__all__'


class BrandBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = BrandBanner
        fields = '__all__'


class BrandSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField()
    offer_contracts = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    campuses = serializers.SerializerMethodField()
    logos = BrandLogoSerializer(many=True, read_only=True)
    banners = BrandBannerSerializer(many=True, read_only=True)

    class Meta:
        model = Brand
        fields = '__all__'

    def get_clients(self, brand):
        return Client.objects.filter(
            buyercontracts__offer_contracts__offer__product__product_group__brand=brand
        ).distinct().values_list('pk', flat=True)

    def get_offer_contracts(self, brand):
        return OfferContract.objects.filter(
            offer__product__product_group__brand=brand
        ).distinct().values_list('pk', flat=True)

    def get_products(self, brand):
        return Product.objects.filter(
            product_group__brand=brand
        ).distinct().values_list('pk', flat=True)

    def get_campuses(self, brand):
        return Campus.objects.filter(
            brand=brand
        ).distinct().values_list('pk', flat=True)


class ProductIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class ProductGroupLogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductGroupLogo
        fields = '__all__'


class ProductGroupBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductGroupBanner
        fields = '__all__'


class ProductGroupSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField()
    offer_contracts = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    brand_data = serializers.SerializerMethodField()
    logos = ProductGroupLogoSerializer(many=True, read_only=True)
    banners = ProductGroupBannerSerializer(many=True, read_only=True)

    class Meta:
        model = ProductGroup
        fields = '__all__'

    def get_clients(self, prod_group):
        return Client.objects.filter(
            buyercontracts__offer_contracts__offer__product__product_group=prod_group
        ).distinct().values_list('pk', flat=True)

    def get_offer_contracts(self, prod_group):
        return OfferContract.objects.filter(
            offer__product__product_group=prod_group
        ).distinct().values_list('pk', flat=True)

    def get_products(self, prod_group):
        return Product.objects.filter(
            product_group=prod_group
        ).distinct().values_list('pk', flat=True)

    def get_brand_data(self, prod_group):
        if hasattr(prod_group, 'brand'):
            return ProductIdNameSerializer(prod_group.brand).data


class ProductSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField()
    offer_contracts = serializers.SerializerMethodField()
    campus_data = serializers.SerializerMethodField()
    brand_data = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = '__all__'

    def get_clients(self, product):
        return Client.objects.filter(
            buyercontracts__offer_contracts__offer__product=product
        ).distinct().values_list('pk', flat=True)

    def get_offer_contracts(self, product):
        return OfferContract.objects.filter(
            offer__product=product
        ).distinct().values_list('pk', flat=True)

    def get_campus_data(self, product):
        if hasattr(product.product_group, 'campus'):
            return ProductIdNameSerializer(product.product_group.campus).data

    def get_brand_data(self, product):
        return ProductIdNameSerializer(product.product_group.brand).data


class CampusSerializer(ProductGroupSerializer):
    class Meta:
        model = Campus
        fields = '__all__'


class EducationProductSerializer(ProductSerializer):
    class Meta:
        model = EducationProduct
        fields = '__all__'


class BannerProductGroupImageBulkDeleteSerializer(serializers.Serializer):
    brand_logos = serializers.ListField()
    brand_banners = serializers.ListField()
    product_group_logos = serializers.ListField()
    product_group_banners = serializers.ListField()
