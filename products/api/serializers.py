from rest_framework import serializers

from products.models import *


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ['name']


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['name', 'brand']


class VerticalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vertical
        fields = ['name', 'product']


class VerticalAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = VerticalAttribute
        fields = ['name', 'vertical', 'content_type']


class VerticalAttributeContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = VerticalAttributeContent
        fields = '__all__'
