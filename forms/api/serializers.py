import datetime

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


class AdditionalFormContentRelatedSerializer(serializers.Serializer):
    def to_representation(self, instance):
        representation = []
        if hasattr(instance, 'additional_form_content'):
            representation.extend(AdditionalFormContentSerializer(instance.additional_form_content, many=True).data)
        for field in instance.inherited_fields:
            if isinstance(field.get_type_field, form_models.BooleanField):
                if field.booleanfield.additional_form_content.exists():
                    representation.extend(AdditionalFormContentDoubleOptInSerializer(
                        field.booleanfield.additional_form_content, many=True).data)
        return representation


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
    additional_form_content = serializers.SerializerMethodField()
    buyer_contract = serializers.ReadOnlyField()
    offer_contract = serializers.ReadOnlyField()
    apiintegration_contract = serializers.ReadOnlyField()

    class Meta:
        model = form_models.Form
        fields = ['id', 'buyer_contract', 'offer_contract', 'apiintegration_contract', 'fields',
                  'injected_fields', 'additional_form_content']

    # TODO need to write tests
    def get_additional_form_content(self, form):
        """
        This is in an effort to group all additional form content in one place for the api response
        Otherwise boolean field additional form content would be grouped separately
        """
        representation = []
        additional_form_content_pks = []
        if hasattr(form, 'additional_form_content'):
            additional_form_content_pks.extend(form.additional_form_content.values_list('id', flat=True))
            # representation.extend(AdditionalFormContentSerializer(form.additional_form_content, many=True).data)

        additional_form_content_pks.extend(form.get_inherited_fields().filter(
            type=form_constants.FIELD_TYPE_CHECKBOX,
            booleanfield__additional_form_content__isnull=False).values_list(
            'booleanfield__additional_form_content__pk', flat=True))
        additional_form_content = form_models.AdditionalFormContent.objects.filter(pk__in=additional_form_content_pks)
        representation.extend(AdditionalFormContentSerializer(additional_form_content, many=True).data)

        # for field in form.get_inherited_fields():
        #     if isinstance(field.get_type_field, form_models.BooleanField):
        #         if field.booleanfield.additional_form_content.exists():
        #             representation.extend(AdditionalFormContentDoubleOptInSerializer(
        #                 field.booleanfield.additional_form_content, many=True).data)
        return representation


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


# Base Field Serializers
class BaseHiddenFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.BaseHiddenField
        fields = '__all__'


class BaseOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.BaseOption
        fields = '__all__'


class BaseOptionFieldSerializer(serializers.ModelSerializer):
    base_options = BaseOptionSerializer(many=True, read_only=True)

    class Meta:
        model = form_models.BaseOptionField
        fields = '__all__'


class BaseTextFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.BaseTextField
        fields = '__all__'


class BaseBooleanFieldSerializer(serializers.ModelSerializer):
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
        return form_models.Option.clone_base_option(validated_data.get('field'),
                                                    validated_data.get('order'),
                                                    validated_data.get('base_option'))


class OptionFieldSerializer(serializers.ModelSerializer):
    options = OptionGetSerializer(many=True, read_only=True)
    inactive_options = serializers.ReadOnlyField()
    contract = serializers.ReadOnlyField()
    mapping = serializers.CharField(required=False)

    class Meta:
        model = form_models.OptionField
        fields = '__all__'

    def create(self, validated_data):
        return form_models.OptionField.clone_base_field(validated_data.get('form'),
                                                        validated_data.get('order'),
                                                        validated_data.get('base_field'))


class BooleanFieldSerializer(serializers.ModelSerializer):
    contract = serializers.ReadOnlyField()
    mapping = serializers.CharField(required=False)

    class Meta:
        model = form_models.BooleanField
        fields = '__all__'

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
        order = validated_data.get('order') if validated_data.get('order') else 0
        if validated_data.get('base_field'):
            return form_models.HiddenField.clone_base_field(form=validated_data.get('form'),
                                                            order=order,
                                                            base_field=validated_data.get('base_field'))
        return form_models.HiddenField.objects.create(form=validated_data.get('form'),
                                                      mapping=validated_data.get('mapping'),
                                                      deliver=validated_data.get('deliver'),
                                                      required=validated_data.get('required'),
                                                      order=order)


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
