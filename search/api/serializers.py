from rest_framework import serializers

from buyers.models import Offer
from forms.api.serializers import FormSerializer, FieldRelatedField
from forms.models import Form
from leads.forms import LeadDirectSubmissionForm
from integrations.api.serializers import IntegrationSearchSerializer
from neutron.utils import hash_obj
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


class SearchOfferContentProductGroupSerializer(serializers.ModelSerializer):
    banners = serializers.SerializerMethodField()
    logos = serializers.SerializerMethodField()

    class Meta:
        model = ProductGroup
        exclude = ['created_at', 'updated_at']

    @staticmethod
    def get_banners(product_group):
        if product_group.banners.exists():
            serializer = ProductGroupBannerSerializer(product_group.banners.all(), many=True)
        else:
            serializer = BrandBannerSerializer(product_group.brand.banners.all(), many=True)
        return serializer.data

    @staticmethod
    def get_logos(product_group):
        if product_group.logos.exists():
            serializer = ProductGroupLogoSerializer(product_group.logos.all(), many=True)
        else:
            serializer = BrandLogoSerializer(product_group.brand.logos.all(), many=True)
        return serializer.data


class SearchOfferContentCampusSerializer(SearchOfferContentProductGroupSerializer):

    class Meta:
        model = Campus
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
        # TODO HERE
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
        # TODO HERE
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
    def add_required_offer_fields(serialized_form_data):
        lead_direct_submission_keys = LeadDirectSubmissionForm.base_fields

        for field in serialized_form_data['fields']:
            if field['mapping'] in lead_direct_submission_keys:
                del lead_direct_submission_keys[field['mapping']]

        default_fields_needed = [{
            "mapping": field,
            "label": field,
            "order": 0,
            "required": True
        } for field in [*lead_direct_submission_keys.keys()]]
        serialized_form_data['fields'].extend(default_fields_needed)
        return serialized_form_data

    @staticmethod
    def get_offer_form(offer):
        offer_form = offer.contract.form
        serialized_form_data = FormSerializer(offer_form).data
        serialized_form_with_required = CompleteOfferContentSerializer.add_required_offer_fields(serialized_form_data)


        return serialized_form_with_required

    # TODO: want to revisit this as offer_meta currently hardcoded
    @staticmethod
    def get_offer_meta(offer):
        offer_meta = {
            'brand_id': offer.product.product_group.brand.id,
            'brand_name': offer.product.product_group.brand.name,
            'contract_id': offer.contract.id,
            'contract_priority': offer.contract.priority,
            'display_name': offer.name,
            'is_capped': offer.contract.is_capped()[0],
            'offer_id': offer.id,
            'offer_name': offer.name,
            'offer_url': offer.contract.parent.offer_url_template,
            'ppl': offer.contract.parent.rpl,
            'product_id': offer.product.id,
            'status': offer.contract.status,
            'vertical_id': offer.contract.parent.vertical.id
        }
        return offer_meta


class LogoBannerSerializer(serializers.ModelSerializer):
    def get_logos(self, instance):
        if hasattr(instance, 'logos'):
            logos = instance.logos.filter(scale_name='medium').distinct()
            return [logo.image.url for logo in logos if hasattr(logo, 'image')]

    def get_banners(self, instance):
        if hasattr(instance, 'banners'):
            banners = instance.banners.filter(scale_name='medium').distinct()
            return [banner.image.url for banner in banners if hasattr(banner, 'image')]


class SearchCampusSerializer(LogoBannerSerializer):
    logos = serializers.SerializerMethodField()
    banners = serializers.SerializerMethodField()

    class Meta:
        model = Campus
        exclude = ['created_at', 'updated_at', 'brand']


class SearchProductGroupSerializer(LogoBannerSerializer):
    logos = serializers.SerializerMethodField()
    banners = serializers.SerializerMethodField()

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


class SearchBrandSerializer(LogoBannerSerializer):
    logos = serializers.SerializerMethodField()
    banners = serializers.SerializerMethodField()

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
        exclude = ['created_at', 'updated_at']


class SearchEducationProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = EducationProduct
        exclude = ['created_at', 'updated_at']


class SearchProductRelatedSerializer(serializers.Serializer):
    def __init__(self, *args, **kwargs):
        if kwargs.get('vendable_offers'):
            self.vendable_offers = kwargs.pop('vendable_offers')
        super(SearchProductRelatedSerializer, self).__init__(*args, **kwargs)

    def to_representation(self, product):
        """
        This is where unique offer and product hash is added for internal offers
        External offer unique hash should happen on each integration's
        `standardize_response()` method
        """
        # TODO HERE
        if isinstance(product.get_product_type, EducationProduct):
            serializer = SearchEducationProductSerializer(product.educationproduct)
        else:
            serializer = SearchProductSerializer(product)

        offer = self.match_offer_product(product)
        data = dict(serializer.data)
        data.update(self.hash_offer(offer))
        return data

    def match_offer_product(self, product):
        offer = None
        for internal_offer in self.vendable_offers:
            if isinstance(internal_offer, Offer):
                if internal_offer.product == product:
                    offer = internal_offer
                    break
        if not offer:
            raise AssertionError(
                'No offers matched product id: {} - offer id list: {}'.format(
                    product.pk, [offer.pk for offer in self.vendable_offers]))
        return offer

    @staticmethod
    def hash_offer(offer):
        offer_pre_hash = '{}{}'.format(offer.product.pk, offer.pk)
        offer_hash = hash_obj(offer_pre_hash)
        return {'offer_id': offer.pk,
                'offer_hash': offer_hash}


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
                fields = form.offercontract.inherited_fields
                for field in fields:
                    base_field = field.get_type_field.base_field.pk
                    if base_field not in base_fields:
                        base_fields.append(base_field)
                        return_fields.append(FieldRelatedField(field).data)
        return return_fields


class SearchAPISerializer(serializers.Serializer):
    """
    This serializer attempts to take a Queryset of vendable_offers and turn them inside-out,
    with brand at the highest level. The final result will be structured as follows:
    {
        'id': ParentSearch.id,
        'offers': [
            {
                {brand_data - id, name, etc..},
                'product_groups': [
                    {product_group_data - id, name, etc..},
                    'products': [
                        {product_data - including it's offer_id and offer_hash}
                    ],
                ],
                'custom_questions': [
                    {field_data - for all fields in each vendable_offer.contract.form.inherited_fields}
                    (fields do a check on their base_field to remove any duplicates)
                ]
            }
        ]
    }
    The goal of this structure is to remove any duplication of product_groups and brands -
    returning a clean and concise response in a standardized hierarchy
    """
    id = serializers.IntegerField()
    offers = serializers.SerializerMethodField()

    def __init__(self, *args, **kwargs):
        super(SearchAPISerializer, self).__init__(*args, **kwargs)
        # Including this for `save_internal_results()` in search view
        self.internal_offers = []
        self.offer_hashes = {}

    def format_offers(self, products, vendable_offers):
        serializer = SearchProductRelatedSerializer(products, many=True, vendable_offers=vendable_offers)
        data = serializer.data
        for product_data in data:
            self.offer_hashes.update({
                product_data.get('offer_hash'): product_data.get('offer_id')
            })
        return data

    def get_offers(self, results):
        vendable_offer_list = results.get('offers')
        external_offers = []
        brand_list = []
        for offer in vendable_offer_list:
            # Internal offers need formatted
            if isinstance(offer, Offer):
                brand = offer.product.product_group.brand
                # Removing any brand duplication
                if brand.pk not in brand_list:
                    brand_list.append(brand.pk)

                    self.internal_offers.append({
                        # brand data
                        **dict(SearchBrandSerializer(brand).data),
                        # product_group data - unique based on vendable offers and brand
                        'product_groups': [{
                            **dict(SearchProductGroupRelatedSerializer(product_group).data),
                            # product data - unique based on product_group and vendable_offer_list
                            'products': self.format_offers(product_group.product_set.filter(
                                offer__in=vendable_offer_list).distinct(), vendable_offers=vendable_offer_list)
                        } for product_group in brand.productgroup_set.filter(
                            product__offer__in=vendable_offer_list, brand=brand).distinct()
                        ],
                        # form data - labeled as `custom_questions`.
                        # all vendable offer form fields (including inherited) within a brand's
                        # vendable offers will be added to this list.
                        # only one of each field cloned from any base field will be added (no duplicate fields)
                        **dict(SearchFormRelatedSerializer(Form.objects.filter(
                            pk__in=brand.productgroup_set.filter(
                                product__offer__in=vendable_offer_list, brand=brand
                            ).distinct().values_list('product__offer__contract__form__pk', flat=True))
                        ).data),
                        'tags': list(offer.contract.inherited_tags.values_list('name', flat=True))
                    })
            else:
                # External offers will already be formatted -
                # see each IntegrationSearch model's `standardize_response()` method
                external_offers.append(offer)
        return self.internal_offers + external_offers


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
