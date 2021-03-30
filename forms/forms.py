from django import forms

from forms import constants as form_constants
from forms.models import BaseOptionField, BaseTextField, \
    Field, Form, InjectedField, InjectedFieldType


class BuyerContractCreateFieldsForm(forms.Form):
    contract_forms = forms.ModelMultipleChoiceField(
        queryset=Form.objects.all())
    label = forms.CharField(max_length=255)
    mapping = forms.CharField(max_length=255)
    order = forms.IntegerField(initial=0)
    deliver = forms.BooleanField(required=False)


class BuyerContractCreateTextFieldForm(BuyerContractCreateFieldsForm):
    base_field = forms.ModelChoiceField(queryset=BaseTextField.objects.all())
    type = forms.ChoiceField(choices=form_constants.TEXT_FIELD_TYPE_CHOICES)


class BuyerContractCreateOptionFieldForm(BuyerContractCreateFieldsForm):
    base_field = forms.ModelChoiceField(queryset=BaseOptionField.objects.all())
    type = forms.ChoiceField(choices=form_constants.OPTION_FIELD_TYPE_CHOICES)


class BuyerContractDeleteFieldsForm(forms.Form):
    form = forms.ModelChoiceField(queryset=Form.objects.all())
    fields = forms.ModelMultipleChoiceField(queryset=Field.objects.all())

    def clean(self):
        if self.cleaned_data.get('fields') and self.cleaned_data.get('form'):
            valid_fields = self.cleaned_data['form'].fields.filter(
                pk__in=self.cleaned_data['fields'].values('pk')).values_list('pk', flat=True)
            fields = self.cleaned_data['fields'].values_list('pk', flat=True)

            invalid_fields = list(set(fields) - set(valid_fields))
            if invalid_fields:
                err = forms.ValidationError('{} does not have the selected field(s): {}'.format(
                    self.cleaned_data['form'], invalid_fields))
                self.add_error('fields', err)


class BuyerContractCreateInjectedFieldTypeForm(forms.Form):
    field_type = forms.CharField(max_length=255)


class BuyerContractCreateInjectedFieldForm(forms.Form):
    contract_forms = forms.ModelMultipleChoiceField(
        queryset=Form.objects.all())
    field_type = forms.ModelChoiceField(
        queryset=InjectedFieldType.objects.all())
    field_key = forms.CharField(max_length=255)
    field_value = forms.CharField(max_length=255, required=False)
    posting_params = forms.CharField(max_length=255, required=False)


class BuyerContractDeleteInjectedFieldsForm(forms.Form):
    form = forms.ModelChoiceField(queryset=Form.objects.all())
    injected_fields = forms.ModelMultipleChoiceField(queryset=InjectedField.objects.all())

    def clean(self):
        valid_injected_fields = self.cleaned_data['form'].injected_fields.filter(
            pk__in=self.cleaned_data['injected_fields'].values('pk')).values_list('pk', flat=True)
        injected_fields = self.cleaned_data['injected_fields'].values_list('pk', flat=True)
        invalid_injected_fields = list(set(injected_fields) - set(valid_injected_fields))
        if invalid_injected_fields:
            err = forms.ValidationError('{} does not have the selected injected field(s): {}'.format(
                self.cleaned_data['form'], invalid_injected_fields))
            self.add_error('injected_fields', err)


class ContractAdditionalFormContentForm(forms.Form):
    contract_forms = forms.ModelMultipleChoiceField(
        queryset=Form.objects.all())
    additional_content_type = forms.ChoiceField(
        choices=form_constants.ADDITIONAL_FORM_CONTENT_TYPE_CHOICES)
    additional_content_block = forms.CharField(widget=forms.Textarea())


class ContractAdditionalFormContentTcpaForm(ContractAdditionalFormContentForm):
    leadid_toggle = forms.BooleanField(required=False)
    double_optin = forms.BooleanField(required=False)
