from rest_framework import serializers

from buyers.models import Offer
from forms.api.serializers import FormSerializer, FieldRelatedField
from forms.models import Form
from integrations.api.serializers import IntegrationSearchSerializer
from products.api.serializers import BrandBannerSerializer, \
    BrandLogoSerializer, ProductGroupBannerSerializer, ProductGroupLogoSerializer
from products.models.core_models import Brand, Product, ProductGroup
from products.models.education_models import Campus, EducationProduct
from search.models import InternalSearch, ParentSearch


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
        return ProductGroupBannerSerializer(banners, many=True).data

    @staticmethod
    def get_logos(campus):
        logos = campus.logos.all()
        return ProductGroupLogoSerializer(logos, many=True).data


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
    offer_contract = serializers.SerializerMethodField()

    class Meta:
        model = Offer
        exclude = ['created_at', 'updated_at', 'contract']

    @staticmethod
    def get_offer_contract(offer):
        return offer.contract.pk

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


class SearchCampusSerializer(serializers.ModelSerializer):

    class Meta:
        model = Campus
        exclude = ['created_at', 'updated_at', 'brand']


class SearchProductGroupSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProductGroup
        exclude = ['created_at', 'updated_at', 'brand']


class SearchProductGroupRelatedSerializer(serializers.Serializer):
    def to_representation(self, product_group):
        if isinstance(product_group.get_product_group_type, Campus):
            serializer = SearchCampusSerializer(product_group.campus)
        else:
            serializer = SearchProductGroupSerializer(product_group)
        return serializer.data


class SearchBrandSerializer(serializers.ModelSerializer):

    class Meta:
        model = Brand
        exclude = ['created_at', 'updated_at']


class SearchFormSerializer(FormSerializer):

    class Meta:
        model = Form
        fields = ['id', 'fields', 'injected_fields', 'additional_form_content']


class SearchProductSerializer(serializers.ModelSerializer):

    class Meta:
        model = Product
        fields = '__all__'


class SearchEducationProductSerializer(serializers.ModelSerializer):

    class Meta:
        model = EducationProduct
        fields = '__all__'


class SearchProductRelatedSerializer(serializers.Serializer):
    def __init__(self, *args, **kwargs):
        if kwargs.get('vendable_offers'):
            self.vendable_offers = kwargs.pop('vendable_offers')
        super(SearchProductRelatedSerializer, self).__init__(*args, **kwargs)

    def to_representation(self, product):
        # There shouldn't be a case where more than one offer comes back
        # calling .filter().first() (instead of .get()) here just in case
        offer = self.vendable_offers.filter(product=product).first()
        if isinstance(product.get_product_type, EducationProduct):
            serializer = SearchEducationProductSerializer(product.educationproduct)
        else:
            serializer = SearchProductSerializer(product)
            # TODO
        offer_hash = None  # hash some values from offer and product together
        data = dict(serializer.data)
        data.update({'offer_id': offer.pk,
                     'offer_hash': offer_hash})
        return data


class SearchOfferSerializer(serializers.Serializer):
    brand = serializers.SerializerMethodField()
    product_group = serializers.SerializerMethodField()
    custom_questions = serializers.SerializerMethodField()
    product = SearchProductSerializer()

    class Meta:
        model = Offer
        fields = ['id', 'name', 'brand', 'product_group', 'custom_questions', 'product']

    def get_brand(self, offer):
        return SearchBrandSerializer(offer.product.product_group.brand).data

    def get_product_group(self, offer):
        return SearchProductGroupRelatedSerializer(offer.product.product_group).data

    def get_custom_questions(self, offer):
        # TODO need to return inherited fields in this serializer
        return SearchFormSerializer(offer.contract.form).data

    def get_product(self, offer):
        return SearchProductSerializer(offer.product).data


class SearchFormRelatedSerializer(serializers.Serializer):
    custom_questions = serializers.SerializerMethodField()

    def get_custom_questions(self, forms):
        return_fields = []
        base_fields = []
        for form in forms:
            if hasattr(form, 'offercontract'):
                fields = form.offercontract.inherited_form
                fields |= form.fields.all()
                for field in fields:
                    base_field = field.get_type_field.base_field.pk
                    if base_field not in base_fields:
                        base_fields.append(base_field)
                        return_fields.append(FieldRelatedField(field).data)
        return return_fields


class SearchAPISerializer(serializers.Serializer):
    id = serializers.IntegerField()
    internal_offers = serializers.SerializerMethodField()
    external_offers = serializers.ListField()

    def get_internal_offers(self, results):
        vendable_offers = results.get('internal_offers')
        formatted_offers = []
        brand_list = []
        for offer in vendable_offers:
            brand = offer.product.product_group.brand
            if brand.pk not in brand_list:
                brand_list.append(brand.pk)

                formatted_offers.append({
                    **dict(SearchBrandSerializer(brand).data),
                    'product_groups': [{
                        **dict(SearchProductGroupRelatedSerializer(product_group).data),
                        'products': SearchProductRelatedSerializer(product_group.product_set.filter(
                            offer__in=vendable_offers).distinct(), many=True, vendable_offers=vendable_offers).data
                    } for product_group in brand.productgroup_set.filter(
                        product__offer__in=vendable_offers, brand=brand).distinct()
                    ],
                    **dict(SearchFormRelatedSerializer(Form.objects.filter(
                        pk__in=brand.productgroup_set.filter(
                            product__offer__in=vendable_offers, brand=brand
                        ).distinct().values_list('product__offer__contract__form__pk', flat=True))
                    ).data),
                })
        return formatted_offers


class InternalSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = InternalSearch
        fields = '__all__'


class ParentSearchSerializer(serializers.ModelSerializer):
    internal_searches = InternalSearchSerializer(read_only=True, many=True)
    integration_searches = IntegrationSearchSerializer(read_only=True, many=True)

    class Meta:
        model = ParentSearch
        fields = ['id', 'created_at', 'vertical', 'campaign', 'search_params',
                  'internal_searches', 'integration_searches']
