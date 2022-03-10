import datetime

from django.db.models import QuerySet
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


# Base Field Serializers
class BaseHiddenFieldSerializer(serializers.ModelSerializer):
    name_mutable = serializers.ReadOnlyField()

    class Meta:
        model = form_models.BaseHiddenField
        exclude = ['created_at', 'updated_at']


class BaseOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = form_models.BaseOption
        fields = '__all__'


class BaseOptionFieldSerializer(serializers.ModelSerializer):
    base_options = BaseOptionSerializer(many=True, read_only=True)
    name_mutable = serializers.ReadOnlyField()

    class Meta:
        model = form_models.BaseOptionField
        exclude = ['created_at', 'updated_at']


class BaseTextFieldSerializer(serializers.ModelSerializer):
    name_mutable = serializers.ReadOnlyField()

    class Meta:
        model = form_models.BaseTextField
        exclude = ['created_at', 'updated_at']


class BaseBooleanFieldSerializer(serializers.ModelSerializer):
    name_mutable = serializers.ReadOnlyField()

    class Meta:
        model = form_models.BaseBooleanField
        exclude = ['created_at', 'updated_at']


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
    additional_form_content_data = serializers.SerializerMethodField()

    class Meta:
        model = form_models.BooleanField
        fields = '__all__'

    def get_label(self, boolean_field):
        if boolean_field.additional_form_content:
            return boolean_field.additional_form_content.additional_content_block
        return boolean_field.label

    def get_additional_form_content_data(self, boolean_field):
        if boolean_field.additional_form_content:
            return AdditionalFormContentDoubleOptInSerializer(boolean_field.additional_form_content).data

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


class TextFieldCleaningSerializer(serializers.ModelSerializer):
    base_field = serializers.ReadOnlyField()
    form = serializers.ReadOnlyField()

    class Meta:
        model = form_models.TextField
        fields = "__all__"


class HiddenFieldCleaningSerializer(serializers.ModelSerializer):
    base_field = serializers.ReadOnlyField()
    form = serializers.ReadOnlyField()
    mapping = serializers.CharField(required=False)

    class Meta:
        model = form_models.HiddenField
        fields = "__all__"


class OptionFieldCleaningSerializer(serializers.ModelSerializer):
    base_field = serializers.ReadOnlyField()
    form = serializers.ReadOnlyField()

    class Meta:
        model = form_models.OptionField
        fields = "__all__"


class BooleanFieldCleaningSerializer(serializers.ModelSerializer):
    base_field = serializers.ReadOnlyField()
    form = serializers.ReadOnlyField()
    additional_form_content = serializers.ReadOnlyField()

    class Meta:
        model = form_models.BooleanField
        fields = "__all__"


class OptionCleaningSerializer(serializers.ModelSerializer):
    field = OptionFieldSerializer(read_only=True)
    base_option = BaseOptionSerializer(read_only=True)

    class Meta:
        model = form_models.Option
        fields = "__all__"


class BaseOptionCleaningSerializer(serializers.ModelSerializer):
    field = BaseOptionFieldSerializer(read_only=True)

    class Meta:
        model = form_models.BaseOption
        fields = "__all__"


class BulkUpdateParentSerializer(serializers.Serializer):
    def update_fields(self, serializer, field_type, data):
        if isinstance(field_type, QuerySet):
            field_instance = field_type
        else:
            model = field_type.__class__
            field_instance = model.objects.filter(pk=field_type.pk)
        field_instance.update(**serializer.validated_data)
        # need to add id to data for the next iteration
        data['id'] = field_instance.first().pk


class FormFieldsBulkUpdateCleaningSerializer(BulkUpdateParentSerializer):
    def get_type_field(self, field):
        if hasattr(field, 'textfield'):
            return field.textfield, TextFieldCleaningSerializer, \
                   TextFieldSerializer
        elif hasattr(field, 'optionfield'):
            return field.optionfield, OptionFieldCleaningSerializer, \
                   OptionFieldSerializer
        elif hasattr(field, 'booleanfield'):
            return field.booleanfield, BooleanFieldCleaningSerializer, \
                   BooleanFieldSerializer
        elif hasattr(field, 'hiddenfield'):
            return field.hiddenfield, HiddenFieldCleaningSerializer, \
                   HiddenFieldSerializer
        return None

    def to_internal_value(self, data):
        # serializers throw an error if passed id
        field_id = data.pop('id')
        if data:
            field = form_models.Field.objects.get(pk=field_id)
            field_type, validation_serializer, return_serializer = self.get_type_field(field)
            serializer = validation_serializer(data=data)
            if serializer.is_valid():
                self.update_fields(serializer, field_type, data)
                field_type.refresh_from_db()
                return return_serializer(field_type).data
            raise serializers.ValidationError(serializer.errors)
        return {'error': 'Pass at least one attribute to update.'}


class OptionBulkUpdateSerializer(BulkUpdateParentSerializer):
    def to_internal_value(self, data):
        option_id = data.pop('id')
        if data:
            option = form_models.Option.objects.filter(pk=option_id)
            validation_serializer = OptionCleaningSerializer(data=data)
            data['id'] = option_id
            if validation_serializer.is_valid():
                self.update_fields(validation_serializer, option, data)
                return OptionGetSerializer(option.first()).data
            raise serializers.ValidationError(validation_serializer.errors)
        return {'error': 'Pass at least one attribute to update.'}


class BaseOptionBulkUpdateSerializer(BulkUpdateParentSerializer):
    def to_internal_value(self, data):
        base_option_id = data.pop('id')
        if data:
            base_option = form_models.BaseOption.objects.filter(pk=base_option_id)
            validation_serializer = BaseOptionCleaningSerializer(data=data)
            if validation_serializer.is_valid():
                self.update_fields(validation_serializer, base_option, data)
                return BaseOptionSerializer(base_option.first()).data
            raise serializers.ValidationError(validation_serializer.errors)
        return {'error': 'Pass at least one attribute to update.'}
