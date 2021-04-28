from rest_framework import serializers

from buyers.models import BuyerContract, Offer, OfferContract
from forms.api.serializers import FieldRelatedField
from products.models.core_models import Brand, Product, ProductGroup
from products.models.education_models import Campus, EducationProduct


class SearchProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        exclude = ['created_at', 'updated_at']


class SearchEducationProductSerialzer(serializers.ModelSerializer):
    class Meta:
        model = EducationProduct
        exclude = ['created_at', 'updated_at']


class SearchCampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        exclude = ['created_at', 'updated_at']


class SearchProductGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductGroup
        exclude = ['created_at', 'updated_at']


class SearchOfferSerializer(serializers.ModelSerializer):
    offer_id = serializers.SerializerMethodField()
    offer_name = serializers.SerializerMethodField()
    product_group = serializers.SerializerMethodField()
    product = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        ordering = ['-parent__priority']
        fields = ['offer_id', 'offer_name', 'product_group', 'product']

    def get_offer_id(self, obj):
        return obj.id

    def get_offer_name(self, obj):
        return obj.name

    def get_product_group(self, obj):
        if hasattr(obj.product, 'educationproduct'):
            if hasattr(obj.product.educationproduct.product_group, 'campus'):
                obj_campus = Campus.objects.get(
                    pk=obj.product.educationproduct.product_group.campus.pk)
                return SearchCampusSerializer(obj_campus,
                                              read_only=True).data
        else:
            obj_product_group = ProductGroup.objects.get(
                pk=obj.product.product_group.pk)
            return SearchProductGroupSerializer(obj_product_group,
                                                read_only=True).data

    def get_product(self, obj):
        if hasattr(obj.product, 'educationproduct'):
            obj_product = EducationProduct.objects.get(pk=obj.product.pk)
            return SearchEducationProductSerialzer(obj_product,
                                                   read_only=True).data
        else:
            obj_product = Product.objects.get(pk=obj.product.pk)
            return SearchProductSerializer(obj_product,
                                           read_only=True).data


class SearchOfferContractSerializer(serializers.ModelSerializer):
    contract_id = serializers.SerializerMethodField()
    contract_name = serializers.SerializerMethodField()

    class Meta:
        model = OfferContract
        ordering = ['-priority']
        fields = ['contract_id', 'contract_name', 'parent']

    @staticmethod
    def get_contract_id(offer_contract):
        return offer_contract.id

    @staticmethod
    def get_contract_name(offer_contract):
        return offer_contract.name


class SearchBuyerContractSerializer(serializers.ModelSerializer):
    contract_id = serializers.SerializerMethodField()
    contract_name = serializers.SerializerMethodField()
    fields = FieldRelatedField(many=True, read_only=True)

    class Meta:
        model = BuyerContract
        ordering = ['-priority', '-rpl']
        fields = ['contract_id', 'contract_name', 'client', 'parent',
                  'buyer_group', 'revenue_method', 'fields', 'is_capped']

    @staticmethod
    def get_contract_id(buyer_contract):
        return buyer_contract.id

    @staticmethod
    def get_contract_name(buyer_contract):
        return buyer_contract.name


class SearchBrandSerializer(serializers.ModelSerializer):
    brand_id = serializers.SerializerMethodField()
    brand_name = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        fields = ['brand_id', 'brand_name']

    @staticmethod
    def get_brand_id(brand):
        return brand.id

    @staticmethod
    def get_brand_name(brand):
        return brand.name
