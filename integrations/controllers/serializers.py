from rest_framework import serializers


class SearchStandardizedEducationProductSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    short_description = serializers.CharField()
    area_of_interest = serializers.CharField()
    degree_level = serializers.CharField()
    description = serializers.CharField()
    offer_hash = serializers.CharField()


class SearchStandardizedProductSerializer(serializers.Serializer):
    def to_representation(self, product):
        if product.vertical == 'education':
            return SearchStandardizedEducationProductSerializer(product).data
        raise serializers.ValidationError('You must associate product: {} with a vertical'.format(product.name))


class SearchStandardizedProductGroupSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    short_description = serializers.CharField()
    is_online = serializers.BooleanField()
    address1 = serializers.CharField()
    address2 = serializers.CharField()
    city = serializers.CharField()
    state = serializers.CharField()
    postal_code = serializers.CharField()
    phone_type = serializers.CharField()
    phone_number = serializers.CharField()
    phone_extension = serializers.CharField()
    description = serializers.CharField()
    products = SearchStandardizedProductSerializer(many=True)


class SearchStandardizedCustomQuestionOptionSerializer(serializers.Serializer):
    id = serializers.CharField()
    order = serializers.IntegerField()
    label = serializers.CharField()
    value = serializers.CharField()


class SearchStandardizedCustomQuestionSerializer(serializers.Serializer):
    id = serializers.CharField()
    type = serializers.CharField()
    mapping = serializers.CharField()
    label = serializers.CharField()
    order = serializers.IntegerField()
    required = serializers.BooleanField()
    value = serializers.CharField()
    options = SearchStandardizedCustomQuestionOptionSerializer(many=True)


class SearchStandardizeOfferSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()
    short_description = serializers.CharField()
    website = serializers.URLField()
    # TODO add logo - also on standardize methods
    product_groups = SearchStandardizedProductGroupSerializer(many=True)
    custom_questions = SearchStandardizedCustomQuestionSerializer(many=True)


class SearchStandardizedResultSerializer(serializers.Serializer):
    """
    Use this with the SearchResultController to build and serialize standardized offers from APIs
    """
    id = serializers.CharField()
    offers = SearchStandardizeOfferSerializer(many=True)
