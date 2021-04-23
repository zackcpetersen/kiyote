from rest_framework import serializers

from buyers.models import BuyerContract, OfferContract
from forms.models import TextField, OptionField, BooleanField, Form, Option, \
    BaseTextField, BaseOptionField, BaseOption, BaseBooleanField, \
    InjectedField, InjectedFieldType, AdditionalFormContentTcpa


class TextFieldSerializer(serializers.ModelSerializer):
    contract = serializers.ReadOnlyField()
    type = serializers.ReadOnlyField()

    class Meta:
        model = TextField
        fields = '__all__'

    def create(self, validated_data):
        return TextField.clone_base_field(validated_data.get('form'),
                                          validated_data.get('order'),
                                          validated_data.get('base_field'))


class FieldRelatedField(serializers.RelatedField):
    def to_representation(self, field):
        if isinstance(field.get_type_field, TextField):
            serializer = TextFieldSerializer(field.get_type_field)
        elif isinstance(field.get_type_field, OptionField):
            serializer = OptionFieldSerializer(field.get_type_field)
        elif isinstance(field.get_type_field, BooleanField):
            serializer = BooleanFieldSerializer(field.get_type_field)
        else:
            raise Exception('Unexpected subclass type of Field object')
        return serializer.data


class InjectedFieldTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = InjectedFieldType
        fields = '__all__'


class InjectedFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = InjectedField
        fields = '__all__'


class AdditionalFormContentTcpaSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdditionalFormContentTcpa
        fields = '__all__'


class FormSerializer(serializers.ModelSerializer):
    fields = FieldRelatedField(many=True, read_only=True)
    injected_fields = InjectedFieldSerializer(many=True, read_only=True)
    additional_form_content_tcpa = AdditionalFormContentTcpaSerializer(
        many=True, read_only=True)
    buyer_contract = serializers.ReadOnlyField()
    offer_contract = serializers.ReadOnlyField()

    class Meta:
        model = Form
        fields = ['id', 'buyer_contract', 'offer_contract', 'fields',
                  'injected_fields', 'additional_form_content_tcpa']


# Base Field Serializers
class BaseOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = BaseOption
        fields = '__all__'


class BaseOptionFieldSerializer(serializers.ModelSerializer):
    base_options = BaseOptionSerializer(many=True, read_only=True)

    class Meta:
        model = BaseOptionField
        fields = '__all__'


class BaseTextFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = BaseTextField
        fields = '__all__'


class BaseBooleanFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = BaseBooleanField
        fields = '__all__'


class OptionGetSerializer(serializers.ModelSerializer):
    base_option = BaseOptionSerializer(read_only=True)

    class Meta:
        model = Option
        fields = '__all__'


class OptionPostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = '__all__'

    def create(self, validated_data):
        return Option.clone_base_option(validated_data.get('field'),
                                        validated_data.get('order'),
                                        validated_data.get('base_option'))


class OptionFieldSerializer(serializers.ModelSerializer):
    options = OptionGetSerializer(many=True, read_only=True)
    inactive_options = serializers.ReadOnlyField()
    contract = serializers.ReadOnlyField()

    class Meta:
        model = OptionField
        fields = '__all__'

    def create(self, validated_data):
        return OptionField.clone_base_field(validated_data.get('form'),
                                            validated_data.get('order'),
                                            validated_data.get('base_field'))


class BooleanFieldSerializer(serializers.ModelSerializer):
    contract = serializers.ReadOnlyField()

    class Meta:
        model = BooleanField
        fields = '__all__'

    def create(self, validated_data):
        return BooleanField.clone_base_field(validated_data.get('form'),
                                             validated_data.get('order'),
                                             validated_data.get('base_field'))


class ContractParentIdNameSerializer(serializers.Serializer):
    parent = serializers.SerializerMethodField(required=False)
    id = serializers.IntegerField()
    name = serializers.CharField()

    def get_parent(self, contract):
        if hasattr(contract.parent, 'pk'):
            return contract.parent.pk


class UsedBaseFieldSerializer(serializers.Serializer):
    buyer_contract = serializers.SerializerMethodField()
    offer_contract = serializers.SerializerMethodField()
    used_fields = serializers.ListField(read_only=True)

    def get_buyer_contract(self, data):
        if isinstance(data.get('contract'), BuyerContract):
            return ContractParentIdNameSerializer(data['contract']).data

    def get_offer_contract(self, data):
        if isinstance(data.get('contract'), OfferContract):
            return ContractParentIdNameSerializer(data['contract']).data
