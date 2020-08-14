from django import forms
from django.forms import BooleanField, CharField, ChoiceField, Form, IntegerField, ModelChoiceField, \
    ModelMultipleChoiceField
from buyers.models import BuyerContract
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm
from forms import constants as form_constants
from forms.models import BaseTextField, BaseOptionField, Field


class BuyerContractCapsForm(CapsForm):
    buyer_contract = ModelChoiceField(queryset=BuyerContract.objects.all())


class BuyerContractStatusForm(ContractUpdateStatusForm):
    contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())


class BuyerContractCreateFieldsForm(Form):
    # TODO can this inherit from ModelForm? could replace fields w/ class Meta: model = Field
    #  - same with two forms below
    contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())
    label = CharField(max_length=255)
    mapping = CharField(max_length=255)
    order = IntegerField(min_value=1)
    deliver = BooleanField(required=False)


class BuyerContractCreateTextFieldForm(BuyerContractCreateFieldsForm):
    base_field = ModelChoiceField(queryset=BaseTextField.objects.all())
    type = ChoiceField(choices=form_constants.TEXT_FIELD_TYPE_CHOICES)


class BuyerContractCreateOptionFieldForm(BuyerContractCreateFieldsForm):
    base_field = ModelChoiceField(queryset=BaseOptionField.objects.all())
    type = ChoiceField(choices=form_constants.OPTION_FIELD_TYPE_CHOICES)


class BuyerContractDeleteFieldsForm(Form):
    contract = ModelChoiceField(queryset=BuyerContract.objects.all())
    fields = ModelMultipleChoiceField(queryset=Field.objects.all())

    def clean(self):
        if self.cleaned_data.get('fields') and self.cleaned_data.get('contract'):
            valid_fields = self.cleaned_data['contract'].form.fields.filter(
                pk__in=self.cleaned_data['fields'].values('pk')).values_list('pk', flat=True)
            fields = self.cleaned_data['fields'].values_list('pk', flat=True)

            invalid_fields = list(set(fields) - set(valid_fields))
            if invalid_fields:
                err = forms.ValidationError('{} does not have the selected field(s): {}'.format(
                    self.cleaned_data['contract'], invalid_fields))
                self.add_error('fields', err)
