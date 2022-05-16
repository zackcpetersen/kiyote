from rest_framework import serializers

from buyers.models import Offer, BuyerContract
from buyers.api.serializers import BuyerIdNameSerializer, BuyerIdNameSlugSerializer
from forms.api.serializers import AdditionalFormContentSerializer, FormSerializer, \
    FieldRelatedField, HiddenFieldSerializer
from forms.models import AdditionalFormContent, Field, Form, HiddenField
from leads.forms import LeadDirectSubmissionForm
from integrations.api.serializers import IntegrationSearchSerializer
from kiyote.utils import hash_obj
from partners.models import PartnerContract
from products.api import serializers as product_serializers
from products.models import core_models
from products.models import education_models
from products.models import employment_models
from search.models import InternalSearch, ParentSearch


class SearchOfferContentBrandSerializer(serializers.ModelSerializer):
    banners = serializers.SerializerMethodField()
    logos = serializers.SerializerMethodField()

    class Meta:
        model = core_models.Brand
        exclude = ['created_at', 'updated_at']

    @staticmethod
    def get_banners(brand):
        return product_serializers.BrandBannerSerializer(brand.banners.all(), many=True).data

    @staticmethod
    def get_logos(brand):
        return product_serializers.BrandLogoSerializer(brand.logos.all(), many=True).data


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
        return product_serializers.ProductGroupRelatedSerializer(offer.product.product_group).data

    @staticmethod
    def get_product(offer):
        return product_serializers.ProductRelatedSerializer(offer.product).data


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
            'ppl': offer.contract.parent.inherited_rpl,
            'product_id': offer.product.id,
            'status': offer.contract.status,
            'vertical_id': offer.contract.parent.vertical.id
        }
        return offer_meta


class LogoBannerSerializer(serializers.ModelSerializer):
    logos = serializers.SerializerMethodField()
    banners = serializers.SerializerMethodField()

    def get_logos(self, instance):
        if hasattr(instance, 'logos'):
            logos = instance.logos.filter(scale_name='medium', image__isnull=False).distinct()
            return [logo.image.url for logo in logos]

    def get_banners(self, instance):
        if hasattr(instance, 'banners'):
            banners = instance.banners.filter(scale_name='medium', image__isnull=False).distinct()
            return [banner.image.url for banner in banners]


class SearchBrandSerializer(LogoBannerSerializer):
    logos = serializers.SerializerMethodField()
    banners = serializers.SerializerMethodField()

    class Meta:
        model = core_models.Brand
        exclude = ['created_at', 'updated_at']


class SearchCampusSerializer(LogoBannerSerializer):
    class Meta:
        model = education_models.Campus
        exclude = ['created_at', 'updated_at', 'brand']


class SearchEmploymentLocationSerializer(LogoBannerSerializer):
    class Meta:
        model = employment_models.EmploymentLocation
        exclude = ['created_at', 'updated_at', 'brand']


class SearchProductGroupRelatedSerializer(serializers.Serializer):
    def to_representation(self, product_group):
        product_group_type = product_group.get_product_group_type
        if isinstance(product_group_type, education_models.Campus):
            return SearchCampusSerializer(product_group_type).data
        elif isinstance(product_group_type, employment_models.EmploymentLocation):
            return SearchEmploymentLocationSerializer(product_group_type).data
        raise serializers.ValidationError('Unexpected subclass of ProductGroup model')


class SearchEducationProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = education_models.EducationProduct
        exclude = ['created_at', 'updated_at']


class SearchEmploymentProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = employment_models.EmploymentProduct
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
        product_type = product.get_product_type
        if isinstance(product_type, education_models.EducationProduct):
            serializer = SearchEducationProductSerializer(product_type)
        elif isinstance(product_type, employment_models.EmploymentProduct):
            serializer = SearchEmploymentProductSerializer(product_type)
        else:
            raise serializers.ValidationError('Unexpected subclass of Product model')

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


class SearchFormRelatedSerializer(serializers.Serializer):
    def __init__(self, *args, lead_data=None, **kwargs):
        super(SearchFormRelatedSerializer, self).__init__(*args, **kwargs)
        self.lead_data = lead_data

    custom_questions = serializers.SerializerMethodField()

    def get_custom_questions(self, forms):
        inherited_fields = Field.objects.none()
        additional_form_content = AdditionalFormContent.objects.none()
        temp_hidden_fields = {'fields': [], 'mappings': []}
        for form in forms:
            initial_inherited_fields = form.get_inherited_fields
            if initial_inherited_fields.exists():
                inherited_fields |= self.create_hidden_fields(initial_inherited_fields, form, temp_hidden_fields)
            additional_form_content |= form.get_inherited_additional_form_content

        fields = FieldRelatedField(inherited_fields.distinct(), many=True).data
        hidden_fields = HiddenFieldSerializer(temp_hidden_fields['fields'], many=True).data
        additional_content = AdditionalFormContentSerializer(additional_form_content.distinct(), many=True).data

        return fields + hidden_fields + additional_content

    def create_hidden_fields(self, inherited_fields, form, temp_hidden_fields):
        """
        This method exists in an attempt to remove duplicate custom questions from being returned in search.
        i.e. Custom form fields (related to an offer or buyer contract) that are also present in the search
        form (email, phone, postal_code, etc..).
        These custom form fields will still need to exist for direct submit and view offer on site, but we
        do not want to ask the user to fill out duplicate info twice during search. We are using base_field
        names to find and remove these duplicates.

        Base field names MUST MATCH the search form or this will not work.
        """
        for field in inherited_fields:
            if field.get_type_field.base_field:
                base_field_name = field.get_type_field.base_field_name
                field_value = self.lead_data.get(base_field_name)
                field_mapping = field.mapping
                if field_value and field_mapping not in temp_hidden_fields['mappings']:
                    # Intentionally NOT calling .objects.create()
                    # DO NOT SAVE to the database, this is a TEMPORARY field
                    temp_hidden_field = HiddenField(
                        form=form, mapping=field_mapping,
                        value=field_value, type='hidden',
                        required=True)
                    temp_hidden_fields['fields'].append(temp_hidden_field)
                    temp_hidden_fields['mappings'].append(field_mapping)

        return inherited_fields.exclude(mapping__in=temp_hidden_fields['mappings'])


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

    def __init__(self, *args, lead_data=None, **kwargs):
        super(SearchAPISerializer, self).__init__(*args, **kwargs)
        # Including this for `save_internal_results()` in search view
        self.lead_data = lead_data or {}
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
        internal_offers = [offer for offer in vendable_offer_list if isinstance(offer, Offer)]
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
                                offer__in=internal_offers).distinct(), vendable_offers=vendable_offer_list)
                        } for product_group in brand.productgroup_set.filter(
                            product__offer__in=internal_offers, brand=brand).distinct()
                        ],
                        # form data - labeled as `custom_questions`.
                        # all vendable offer form fields (including inherited) within a brand's
                        # vendable offers will be added to this list.
                        # only one of each field cloned from any base field will be added (no duplicate fields)
                        **dict(SearchFormRelatedSerializer(Form.objects.filter(
                            pk__in=brand.productgroup_set.filter(
                                product__offer__in=internal_offers, brand=brand
                            ).distinct().values_list('product__offer__contract__form__pk', flat=True)),
                            lead_data=self.lead_data).data),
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


class BuyerContractExceptionSerializer(serializers.Serializer):
    exceptions = serializers.SerializerMethodField()
    buyer_contract = serializers.SerializerMethodField()
    buyer_ancestor_data = serializers.SerializerMethodField()
    buyer_client_data = serializers.SerializerMethodField()

    def get_exceptions(self, exceptions):
        return [{
            'title': exception.title if hasattr(exception, 'title') else None,
            'detail': exception.detail if hasattr(exception, 'detail') else None
        } for exception in exceptions]

    def get_buyer_contract(self, exception):
        if exception:
            buyer_contract = exception[0].args[0] if isinstance(exception[0].args[0], BuyerContract) else \
            exception[0].args[1]
            return BuyerIdNameSerializer(buyer_contract).data
        return None

    def get_buyer_ancestor_data(self, exception):
        if exception:
            ancestors = exception[0].args[0].get_ancestors()
            return BuyerIdNameSerializer(ancestors, many=True).data
        return None

    def get_buyer_client_data(self, exception):
        if exception:
            client = exception[0].args[0].client
            return BuyerIdNameSlugSerializer(client).data
        return None


class OfferContractExceptionSerializer(serializers.Serializer):
    exceptions = serializers.SerializerMethodField()
    offer_contract = serializers.SerializerMethodField()
    ancestor_data = serializers.SerializerMethodField()
    client_data = serializers.SerializerMethodField()

    def get_exceptions(self, exceptions):
        return [{
            'title': exception.title if hasattr(exception, 'title') else None,
            'detail': exception.detail if hasattr(exception, 'detail') else None
        } for exception in exceptions]

    def get_offer_contract(self, exception):
        if exception:
            offer_contract = exception[0].args[0]
            return BuyerIdNameSerializer(offer_contract).data
        return None

    def get_ancestor_data(self, exception):
        if exception:
            ancestors = exception[0].args[0].get_ancestors()
            return BuyerIdNameSerializer(ancestors, many=True).data
        return None

    def get_client_data(self, exception):
        if exception:
            client = exception[0].args[0].client
            return BuyerIdNameSlugSerializer(client).data
        return None


class ApiContractExceptionSerializer(serializers.Serializer):
    exceptions = serializers.SerializerMethodField()
    api_contract = serializers.SerializerMethodField()
    ancestor_data = serializers.SerializerMethodField()
    client_data = serializers.SerializerMethodField()

    def get_exceptions(self, exceptions):
        return [{
            'title': exception.title if hasattr(exception, 'title') else None,
            'detail': exception.detail if hasattr(exception, 'detail') else None
        } for exception in exceptions]

    def get_api_contract(self, exception):
        if exception:
            api_contract = exception[0].args[1]
            return BuyerIdNameSerializer(api_contract).data
        return None

    def get_ancestor_data(self, exception):
        if exception:
            ancestors = exception[0].args[1].get_ancestors()
            return BuyerIdNameSerializer(ancestors, many=True).data
        return None

    def get_client_data(self, exception):
        if exception:
            client = exception[0].args[1].client
            return BuyerIdNameSlugSerializer(client).data
        return None


class ProductExceptionSerializer(serializers.Serializer):
    exceptions = serializers.SerializerMethodField()
    product = serializers.SerializerMethodField()
    product_group = serializers.SerializerMethodField()
    brand = serializers.SerializerMethodField()

    def get_exceptions(self, exceptions):
        return [{
            'title': exception.title if hasattr(exception, 'title') else None,
            'detail': exception.detail if hasattr(exception, 'detail') else None
        } for exception in exceptions]

    def get_product(self, exception):
        if exception:
            product = exception[0].args[0]
            return BuyerIdNameSerializer(product).data
        return None

    def get_product_group(self, exception):
        if exception:
            product_group = exception[0].args[0].product_group
            return BuyerIdNameSerializer(product_group).data
        return None

    def get_brand(self, exception):
        if exception:
            brand = exception[0].args[0].product_group.brand
            return BuyerIdNameSerializer(brand).data
        return None


class InternalExceptionSerializer(serializers.Serializer):
    partner_contract = serializers.SerializerMethodField()
    buyer_contract = BuyerContractExceptionSerializer(many=True)
    offer_contract = OfferContractExceptionSerializer(many=True)
    product = ProductExceptionSerializer(many=True)

    def get_partner_contract(self, exceptions):
        if exceptions.get('partner_contract'):
            return [{
                'title': exception.title if hasattr(exception, 'title') else None,
                'detail': exception.detail if hasattr(exception, 'detail') else None
            } for exception in exceptions.get('partner_contract')]
        return []


class InternalOfferSerializer(serializers.Serializer):
    offer_contract = serializers.SerializerMethodField()
    ancestor_data = serializers.SerializerMethodField()
    client_data = serializers.SerializerMethodField()

    def get_offer_contract(self, offer):
        return BuyerIdNameSerializer(offer.contract).data

    def get_ancestor_data(self, offer):
        return BuyerIdNameSerializer(offer.contract.get_ancestors(), many=True).data

    def get_client_data(self, offer):
        return BuyerIdNameSlugSerializer(offer.contract.client).data


class ExternalOfferSerializer(serializers.Serializer):
    api_contract = serializers.SerializerMethodField()
    ancestor_data = serializers.SerializerMethodField()
    client_data = serializers.SerializerMethodField()

    def get_api_contract(self, api_contract):
        return BuyerIdNameSerializer(api_contract).data

    def get_ancestor_data(self, api_contract):
        return BuyerIdNameSerializer(api_contract.get_ancestors(), many=True).data

    def get_client_data(self, api_contract):
        return BuyerIdNameSlugSerializer(api_contract.client).data


class PartnerContractSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    partner_ancestor_data = serializers.SerializerMethodField()
    partner_client_data = serializers.SerializerMethodField()

    def get_partner_ancestor_data(self, partner_contract):
        return BuyerIdNameSerializer(partner_contract.get_ancestors(), many=True).data

    def get_partner_client_data(self, partner_contract):
        return BuyerIdNameSlugSerializer(partner_contract.client).data


class OfferWhySerializer(serializers.Serializer):
    partner_contract = PartnerContractSerializer()
    internal_offers = InternalOfferSerializer(many=True)
    internal_exceptions = InternalExceptionSerializer()
    external_offers = ExternalOfferSerializer(many=True)
    external_exceptions = ApiContractExceptionSerializer(many=True)
