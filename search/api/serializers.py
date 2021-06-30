from rest_framework import serializers

from buyers.models import BuyerContract, Offer, OfferContract
from forms.api.serializers import FieldRelatedField, FormSerializer
from integrations.api.serializers import IntegrationSearchSerializer
from products.api.serializers import BrandBannerSerializer, \
    BrandLogoSerializer, CampusBannerSerializer, CampusLogoSerializer
from products.models.core_models import Brand, Product, ProductGroup
from products.models.education_models import Campus, EducationProduct
from search.models import ParentSearch


class SearchProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        exclude = ['created_at', 'updated_at']


class SearchEducationProductSerializer(serializers.ModelSerializer):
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

    def get_offer_id(self, offer):
        return offer.id

    def get_offer_name(self, offer):
        return offer.name

    def get_product_group(self, offer):
        if hasattr(offer.product, 'educationproduct'):
            if hasattr(offer.product.educationproduct.product_group, 'campus'):
                offer_campus = offer.product.product_group.campus
                return SearchCampusSerializer(offer_campus,
                                              read_only=True).data
        else:
            offer_product_group = offer.product.product_group
            return SearchProductGroupSerializer(offer_product_group,
                                                read_only=True).data

    def get_product(self, offer):
        if hasattr(offer.product, 'educationproduct'):
            offer_product = offer.product.educationproduct
            return SearchEducationProductSerializer(offer_product,
                                                    read_only=True).data
        else:
            offer_product = offer.product
            return SearchProductSerializer(offer_product,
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


class SearchOfferContentBrandSerializer(serializers.ModelSerializer):
    banners = serializers.SerializerMethodField()
    logos = serializers.SerializerMethodField()

    class Meta:
        model = Brand
        exclude = ['created_at', 'updated_at']

    @staticmethod
    def get_banners(brand):
        banners = brand.banners.all()
        return BrandBannerSerializer(banners, many=True).data

    @staticmethod
    def get_logos(brand):
        logos = brand.logos.all()
        return BrandLogoSerializer(logos, many=True).data


class SearchOfferContentCampusSerializer(serializers.ModelSerializer):
    banners = serializers.SerializerMethodField()
    logos = serializers.SerializerMethodField()

    class Meta:
        model = Campus
        exclude = ['created_at', 'updated_at']

    @staticmethod
    def get_banners(campus):
        banners = campus.banners.all()
        return CampusBannerSerializer(banners, many=True).data

    @staticmethod
    def get_logos(campus):
        logos = campus.logos.all()
        return CampusLogoSerializer(logos, many=True).data


class SearchOfferContentProductGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductGroup
        exclude = ['created_at', 'updated_at']


class SearchOfferContentEducationProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationProduct
        exclude = ['created_at', 'updated_at']


class SearchOfferContentProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        exclude = ['created_at', 'updated_at']


class SearchOfferContentSerializer(serializers.ModelSerializer):
    brand = serializers.SerializerMethodField()
    product_group = serializers.SerializerMethodField()
    product = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        exclude = ['created_at', 'updated_at']

    @staticmethod
    def get_brand(offer):
        brand = offer.product.product_group.brand
        return SearchOfferContentBrandSerializer(brand, read_only=True).data

    @staticmethod
    def get_product_group(offer):
        if hasattr(offer.product, 'educationproduct'):
            if hasattr(offer.product.educationproduct.product_group,
                       'campus'):
                offer_campus = offer.product.product_group.campus
                return SearchOfferContentCampusSerializer(offer_campus,
                                                          read_only=True).data
        else:
            offer_product_group = offer.product.product_group
            return SearchOfferContentProductGroupSerializer(
                offer_product_group, read_only=True).data

    @staticmethod
    def get_product(offer):
        if hasattr(offer.product, 'educationproduct'):
            offer_product = offer.product.educationproduct
            return SearchOfferContentEducationProductSerializer(
                offer_product, read_only=True).data
        else:
            offer_product = offer.product
            return SearchOfferContentProductSerializer(offer_product,
                                                       read_only=True).data


class CompleteOfferContentSerializer(serializers.Serializer):
    offer_content = serializers.SerializerMethodField()
    offer_form = serializers.SerializerMethodField()
    offer_meta = serializers.SerializerMethodField()

    @staticmethod
    def get_offer_content(offer):
        return SearchOfferContentSerializer(offer).data

    @staticmethod
    def get_offer_form(offer):
        offer_form = offer.contract.form
        return FormSerializer(offer_form).data

    # TODO: want to revisit this as offer_meta currently hardcoded
    @staticmethod
    def get_offer_meta(offer):
        offer_meta = {
            'brand_id': offer.product.product_group.brand.id,
            'brand_name': offer.product.product_group.brand.name,
            'contract_id': offer.contract.id,
            'contract_priority': offer.contract.priority,
            'display_name': offer.name,
            'is_capped': offer.contract.is_capped(check_ancestors=True)[0],
            'offer_id': offer.id,
            'offer_name': offer.name,
            'offer_url': offer.contract.parent.offer_url_template,
            'ppl': offer.contract.parent.rpl,
            'product_id': offer.product.id,
            'status': offer.contract.status,
            'vertical_id': offer.contract.parent.vertical.id
        }
        return offer_meta


class ParentSearchSerializer(serializers.ModelSerializer):
    integration_searches = IntegrationSearchSerializer(read_only=True, many=True)

    class Meta:
        model = ParentSearch
        fields = ['id', 'created_at', 'updated_at', 'vertical', 'campaign', 'search_params', 'integration_searches']
