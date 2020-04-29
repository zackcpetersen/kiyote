from rest_framework import serializers

from buyers.models import Offer, BuyerContract
from caps.api.serializers import CapsSerializer
from contracts.models import ContractRelation
from deliveries.api.serializers import BuyerDeliverySerializer
from forms.api.serializers import FieldRelatedField, FormSerializer
from products.models.core_models import Address, Product, ProductGroup
from products.models.education_models import Campus


class SearchAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        exclude = ['created_at', 'updated_at']


class SearchProductGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductGroup
        exclude = ['created_at', 'updated_at']


class SearchCampusSerializer(serializers.ModelSerializer):
    address = SearchAddressSerializer(many=False, read_only=True)

    class Meta:
        model = Campus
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


class OfferSerializer(serializers.ModelSerializer):
    form = FieldRelatedField(many=True, read_only=True)
    campus = serializers.SerializerMethodField()
    product = SearchProductSerializer(many=False, read_only=True)
    product_group = SearchProductGroupSerializer(many=False, read_only=True)

    class Meta:
        model = Offer
        exclude = ['created_at', 'updated_at']

    def get_campus(self, obj):
        if hasattr(obj.product, 'educationproduct'):
            if hasattr(obj.product.educationproduct.product_group, 'campus'):
                obj_campus = Campus.objects.get(
                    pk=obj.product.educationproduct.product_group.campus.pk)
                return SearchCampusSerializer(obj_campus, many=False,
                                              read_only=True).data


class BuyerContractSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)
    caps = CapsSerializer(many=False, read_only=True)
    deliveries = BuyerDeliverySerializer(many=True, read_only=True)

    class Meta:
        model = BuyerContract
        fields = ['name', 'client', 'form', 'parent', 'caps', 'geo', 'deliveries']


class PartnerSuppressionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractRelation
        fields = '__all__'
