from rest_framework import serializers

from buyers.models import OfferContract
from clients.models import Client
from products.models import core_models
from products.models import education_models
from products.models import employment_models


class BrandLogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = core_models.BrandLogo
        fields = '__all__'


class BrandBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = core_models.BrandBanner
        fields = '__all__'


class BrandSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField()
    offer_contracts = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    product_groups = serializers.SerializerMethodField()
    logos = BrandLogoSerializer(many=True, read_only=True)
    banners = BrandBannerSerializer(many=True, read_only=True)

    class Meta:
        model = core_models.Brand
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
        return core_models.Product.objects.filter(
            product_group__brand=brand
        ).distinct().values_list('pk', flat=True)

    def get_product_groups(self, brand):
        return core_models.ProductGroup.objects.filter(
            brand=brand
        ).distinct().values_list('pk', flat=True)


class BannerProductGroupImageBulkDeleteSerializer(serializers.Serializer):
    brand_logos = serializers.ListField()
    brand_banners = serializers.ListField()
    product_group_logos = serializers.ListField()
    product_group_banners = serializers.ListField()


class ProductIdNameSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField(max_length=255)


class ProductGroupLogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = core_models.ProductGroupLogo
        fields = '__all__'


class ProductGroupBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = core_models.ProductGroupBanner
        fields = '__all__'


# ---- Product Serializers ---- #
class ProductSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField()
    offer_contracts = serializers.SerializerMethodField()
    product_group_data = serializers.SerializerMethodField()
    brand_data = serializers.SerializerMethodField()
    type = serializers.SerializerMethodField()

    class Meta:
        model = core_models.Product
        fields = '__all__'

    def get_type(self, product):
        product_type = product.get_product_type
        return product_type.__class__.__name__

    def get_clients(self, product):
        return list(Client.objects.filter(
            buyercontracts__offer_contracts__offer__product=product
        ).distinct().values_list('pk', flat=True))

    def get_offer_contracts(self, product):
        return list(OfferContract.objects.filter(
            offer__product=product
        ).distinct().values_list('pk', flat=True))

    def get_product_group_data(self, product):
        if hasattr(product, 'product_group'):
            return ProductIdNameSerializer(product.product_group).data

    def get_brand_data(self, product):
        return ProductIdNameSerializer(product.product_group.brand).data


class EducationProductSerializer(ProductSerializer):
    class Meta:
        model = education_models.EducationProduct
        fields = '__all__'


class EmploymentProductSerializer(ProductSerializer):
    class Meta:
        model = employment_models.EmploymentProduct
        fields = '__all__'


class ProductRelatedSerializer(serializers.Serializer):
    def to_representation(self, product):
        product_type = product.get_product_type
        if isinstance(product_type, education_models.EducationProduct):
            return EducationProductSerializer(product_type).data
        elif isinstance(product_type, employment_models.EmploymentProduct):
            return EmploymentProductSerializer(product_type).data
        raise serializers.ValidationError('Unexpected subclass of Product model')


# ---- Product Group Serializers ---- #
class ProductGroupSerializer(serializers.ModelSerializer):
    clients = serializers.SerializerMethodField()
    offer_contracts = serializers.SerializerMethodField()
    products = serializers.SerializerMethodField()
    brand_data = serializers.SerializerMethodField()
    logos = ProductGroupLogoSerializer(many=True, read_only=True)
    banners = ProductGroupBannerSerializer(many=True, read_only=True)
    type = serializers.SerializerMethodField()

    class Meta:
        model = core_models.ProductGroup
        fields = '__all__'

    def get_type(self, product_group):
        product_group_type = product_group.get_product_group_type
        return product_group_type.__class__.__name__

    def get_clients(self, prod_group):
        return list(Client.objects.filter(
            buyercontracts__offer_contracts__offer__product__product_group=prod_group
        ).distinct().values_list('pk', flat=True))

    def get_offer_contracts(self, prod_group):
        return list(OfferContract.objects.filter(
            offer__product__product_group=prod_group
        ).distinct().values_list('pk', flat=True))

    def get_products(self, prod_group):
        return list(core_models.Product.objects.filter(
            product_group=prod_group
        ).distinct().values_list('pk', flat=True))

    def get_brand_data(self, prod_group):
        if hasattr(prod_group, 'brand'):
            return ProductIdNameSerializer(prod_group.brand).data


class CampusSerializer(ProductGroupSerializer):
    class Meta:
        model = education_models.Campus
        fields = '__all__'


class EmploymentLocationSerializer(ProductGroupSerializer):
    class Meta:
        model = employment_models.EmploymentLocation
        fields = '__all__'


class ProductGroupRelatedSerializer(serializers.Serializer):
    def to_representation(self, product_group):
        product_group_type = product_group.get_product_group_type
        if isinstance(product_group_type, education_models.Campus):
            return CampusSerializer(product_group_type).data
        elif isinstance(product_group_type, employment_models.EmploymentLocation):
            return EmploymentLocationSerializer(product_group_type).data
        raise serializers.ValidationError('Unexpected subclass of ProductGroup model')
