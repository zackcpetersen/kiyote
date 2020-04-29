from rest_framework import serializers

from products.models.core_models import *
from products.models.education_models import *


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = '__all__'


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
    class Meta:
        model = Product
        fields = '__all__'


class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'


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


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = '__all__'
