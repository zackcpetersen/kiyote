from rest_framework import serializers

from buyers.models import BuyerContract
from forms.models import TextField, OptionField, Form, Option, BaseTextField,\
    BaseOptionField, BaseOption


class TextFieldSerializer(serializers.ModelSerializer):
    contract = serializers.ReadOnlyField()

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
        else:
            raise Exception('Unexpected subclass type of Field object')
        return serializer.data


class FormSerializer(serializers.ModelSerializer):
    fields = FieldRelatedField(many=True, read_only=True)

    class Meta:
        model = Form
        fields = ['id', 'fields']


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


class BuyerContractFormSerializer(serializers.ModelSerializer):
    form = FormSerializer(many=False, read_only=True)

    class Meta:
        model = BuyerContract
        fields = ['id', 'name', 'form']
