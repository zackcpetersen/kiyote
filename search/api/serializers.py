from rest_framework import serializers

from buyers.models import BuyerContract, Offer
from forms.api.serializers import FieldRelatedField
from products.models.core_models import Address, Brand, Product, ProductGroup
from products.models.education_models import Campus


class SearchAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        exclude = ['created_at', 'updated_at']


class SearchProductSerializer(serializers.ModelSerializer):
    area_of_interest = serializers.SerializerMethodField()
    degree_level = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    class Meta:
        model = Product
        exclude = ['created_at', 'updated_at']

    def get_area_of_interest(self, obj):
        if hasattr(obj, 'educationproduct'):
            return obj.educationproduct.area_of_interest.title

    def get_degree_level(self, obj):
        if hasattr(obj, 'educationproduct'):
            return obj.educationproduct.degree_level.name

    def get_description(self, obj):
        if hasattr(obj, 'educationproduct'):
            if obj.educationproduct.description:
                return obj.educationproduct.description


class SearchCampusSerializer(serializers.ModelSerializer):
    address = SearchAddressSerializer(many=False, read_only=True)

    class Meta:
        model = Campus
        exclude = ['created_at', 'updated_at']


class SearchProductGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductGroup
        exclude = ['created_at', 'updated_at']


class SearchOfferSerializer(serializers.ModelSerializer):
    product_group = serializers.SerializerMethodField()
    product = SearchProductSerializer(many=False, read_only=True)

    class Meta:
        model = Offer
        exclude = ['created_at', 'updated_at']

    def get_product_group(self, obj):
        if hasattr(obj.product, 'educationproduct'):
            if hasattr(obj.product.educationproduct.product_group, 'campus'):
                obj_campus = Campus.objects.get(
                    pk=obj.product.educationproduct.product_group.campus.pk)
                return SearchCampusSerializer(obj_campus, many=False,
                                              read_only=True).data
        else:
            obj_product_group = ProductGroup.objects.get(
                pk=obj.product.product_group.pk)
            return SearchProductGroupSerializer(obj_product_group, many=False,
                                                read_only=True).data


class SearchBuyerContractSerializer(serializers.ModelSerializer):
    fields = FieldRelatedField(many=True, read_only=True)

    class Meta:
        model = BuyerContract
        fields = ['id', 'name', 'client', 'parent', 'buyer_group',
                  'revenue_method', 'fields']


class SearchBrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ['id', 'name']
