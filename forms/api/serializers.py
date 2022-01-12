import datetime

from django.core.exceptions import ValidationError
from rest_framework import serializers

from buyers.models import BuyerContract, OfferContract
from integrations.models import ApiIntegrationContract
from forms import constants as form_constants
from forms import models as form_models
from buyers.models import BuyerContract, OfferContract


class FieldRelatedField(serializers.Serializer):
    def to_representation(self, field):
        if isinstance(field.get_type_field, form_models.TextField):
            serializer = TextFieldSerializer(field.get_type_field)
        elif isinstance(field.get_type_field, form_models.OptionField):
            serializer = OptionFieldSerializer(field.get_type_field)
        elif isinstance(field.get_type_field, form_models.BooleanField):
            serializer = BooleanFieldSerializer(field.get_type_field)
        elif isinstance(field.get_type_field, form_models.HiddenField):
            serializer = HiddenFieldSerializer(field.get_type_field)
        else:
            raise serializers.ValidationError('Unexpected subclass type of Field object')
        return serializer.data


class InjectedFieldRelatedSerializer(serializers.ModelSerializer):
    def to_representation(self, injected_field):
        if isinstance(injected_field.get_injected_field_type, form_models.CreatedAtInjectedField):
            serializer = CreatedAtInjectedFieldSerializer(injected_field.get_injected_field_type)
        elif isinstance(injected_field.get_injected_field_type, form_models.LeadDataInjectedField):
            serializer = LeadDataInjectedFieldSerializer(injected_field.get_injected_field_type)
        else:
            raise serializers.ValidationError('Unexpected subclass type of InjectedField object')
        return serializer.data


class InjectedFieldBaseSerializer(serializers.ModelSerializer):
    type = serializers.SerializerMethodField()

    def get_type(self, injected_field):
        return injected_field.__class__.__name__


class CreatedAtInjectedFieldSerializer(InjectedFieldBaseSerializer):
    class Meta:
        model = form_models.CreatedAtInjectedField
        fields = '__all__'

    @staticmethod
    def validate_format(datetime_format):
        try:
            testing_datetime = datetime.datetime.now()
            date_string = testing_datetime.strftime(datetime_format)
            valid = datetime.datetime.strptime(date_string, datetime_format)
            if valid < datetime.datetime(year=1901, month=1, day=1):
                help_url = 'https://docs.python.org/3/library/datetime.html#strftime-and-strptime-format-codes'
                raise serializers.ValidationError(
                    'Invalid Format - see {} for details'.format(help_url))
            return datetime_format
        except AttributeError as e:
            raise serializers.ValidationError(e)


class LeadDataInjectedFieldSerializer(InjectedFieldBaseSerializer):
    class Meta:
        model = form_models.LeadDataInjectedField
        fields = '__all__'


class AdditionalFormContentSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.AdditionalFormContent
        fields = '__all__'


class AdditionalFormContentDoubleOptInSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.AdditionalFormContentDoubleOptIn
        fields = '__all__'


class BaseFormSerializer(serializers.ModelSerializer):
    fields = FieldRelatedField(many=True, read_only=True)
    injected_fields = InjectedFieldRelatedSerializer(many=True, read_only=True)
    additional_form_content = AdditionalFormContentSerializer(read_only=True, many=True)
    buyer_contract = serializers.ReadOnlyField()
    offer_contract = serializers.ReadOnlyField()
    apiintegration_contract = serializers.ReadOnlyField()

    class Meta:
        model = form_models.Form
        fields = '__all__'


class FormSerializer(BaseFormSerializer):
    inherited_forms = serializers.SerializerMethodField()

    class Meta:
        model = form_models.Form
        fields = "__all__"

    def get_inherited_forms(self, form):
        contract = form.get_contract_type
        if contract:
            if isinstance(contract, OfferContract):
                ancestors = contract.parent.get_ancestors(include_self=True)
            else:
                ancestors = contract.get_ancestors()
            forms = form_models.Form.objects.filter(pk__in=ancestors.values_list("form__pk", flat=True))
            return BaseFormSerializer(forms, many=True).data


class NameField(serializers.Field):
    def to_representation(self, value):
        if value:
            return value
        return None

    def to_internal_value(self, data):
        field_pk = self.parent.initial_data.get('id')
        field = form_models.BaseField.objects.filter(pk=field_pk)
        if field.first() is None:
            return super(NameField, self).to_internal_value(data=data)
        # comment here?
        field = field.first()
        if field.name_mutable:
            field.name = data
            field.save()
            return field.name
        raise ValidationError("name_mutable is False for BaseField with pk - {}.".format(field_pk))
        # raise ValidationError("BaseField with {} pk does not exist".format(field_pk))


# Base Field Serializers
class BaseFieldSerializer(serializers.ModelSerializer):
    name_mutable = serializers.ReadOnlyField()
    # name = NameField()

    class Meta:
        model = form_models.BaseField
        fields = '__all__'


class BaseHiddenFieldSerializer(BaseFieldSerializer):
    class Meta:
        model = form_models.BaseHiddenField
        fields = '__all__'


class BaseOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.BaseOption
        fields = '__all__'


class BaseOptionFieldSerializer(BaseFieldSerializer):
    base_options = BaseOptionSerializer(many=True, read_only=True)

    class Meta:
        model = form_models.BaseOptionField
        fields = '__all__'


class BaseTextFieldSerializer(BaseFieldSerializer):
    class Meta:
        model = form_models.BaseTextField
        fields = '__all__'


class BaseBooleanFieldSerializer(BaseFieldSerializer):
    class Meta:
        model = form_models.BaseBooleanField
        fields = '__all__'


class TextFieldSerializer(serializers.ModelSerializer):
    contract = serializers.ReadOnlyField()
    type = serializers.ReadOnlyField()
    mapping = serializers.CharField(required=False)

    class Meta:
        model = form_models.TextField
        fields = '__all__'

    def create(self, validated_data):
        return form_models.TextField.clone_base_field(validated_data.get('form'),
                                                      validated_data.get('order'),
                                                      validated_data.get('base_field'))


class OptionGetSerializer(serializers.ModelSerializer):
    base_option = BaseOptionSerializer(read_only=True)

    class Meta:
        model = form_models.Option
        fields = '__all__'


class OptionPostSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.Option
        fields = '__all__'

    def create(self, validated_data):
        base_option = validated_data.get('base_option')
        return form_models.Option.clone_base_option(validated_data.get('field'),
                                                    validated_data.get('order'),
                                                    base_option,
                                                    base_option.score)


class OptionFieldSerializer(serializers.ModelSerializer):
    options = OptionGetSerializer(many=True, read_only=True)
    inactive_options = serializers.ReadOnlyField()
    contract = serializers.ReadOnlyField()
    mapping = serializers.CharField(required=False)

    class Meta:
        model = form_models.OptionField
        fields = '__all__'

    def create(self, validated_data):
        base_field = validated_data.get('base_field')
        return form_models.OptionField.clone_base_field(validated_data.get('form'),
                                                        validated_data.get('order'),
                                                        base_field,
                                                        base_field.weight)


class BooleanFieldSerializer(serializers.ModelSerializer):
    contract = serializers.ReadOnlyField()
    mapping = serializers.CharField(required=False)
    label = serializers.SerializerMethodField()

    class Meta:
        model = form_models.BooleanField
        fields = '__all__'

    def get_label(self, boolean_field):
        if boolean_field.additional_form_content:
            return boolean_field.additional_form_content.additional_content_block
        return boolean_field.label

    def create(self, validated_data):
        return form_models.BooleanField.clone_base_field(validated_data.get('form'),
                                                         validated_data.get('order'),
                                                         validated_data.get('base_field'))


class HiddenFieldSerializer(serializers.ModelSerializer):
    contract = serializers.ReadOnlyField()
    type = serializers.ReadOnlyField()
    mapping = serializers.CharField(required=False)

    class Meta:
        model = form_models.HiddenField
        exclude = ['label', 'order']

    def create(self, validated_data):
        if validated_data.get('base_field'):
            return form_models.HiddenField.clone_base_field(form=validated_data.get('form'),
                                                            order=0,
                                                            base_field=validated_data.get('base_field'))
        return form_models.HiddenField.objects.create(form=validated_data.get('form'),
                                                      mapping=validated_data.get('mapping'),
                                                      deliver=validated_data.get('deliver'),
                                                      required=validated_data.get('required'),
                                                      value=validated_data.get('value'),
                                                      type='hidden')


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
    apiintegration_contract = serializers.SerializerMethodField()
    used_fields = serializers.ListField(read_only=True)

    def get_buyer_contract(self, data):
        if isinstance(data.get('contract'), BuyerContract):
            return ContractParentIdNameSerializer(data['contract']).data

    def get_offer_contract(self, data):
        if isinstance(data.get('contract'), OfferContract):
            return ContractParentIdNameSerializer(data['contract']).data

    def get_apiintegration_contract(self, data):
        if isinstance(data.get('contract'), ApiIntegrationContract):
            return ContractParentIdNameSerializer(data['contract']).data
