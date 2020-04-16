from rest_framework import serializers

from products.models.core_models import *
from products.models.education_models import *


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = '__all__'


class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = '__all__'


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'


class EducationProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationProduct
        fields = '__all__'
