from django import forms

from buyers.models import BuyerContract
from forms import constants as form_constants
from forms.models import BaseOptionField, BaseTextField, Field


class BuyerContractCreateFieldsForm(forms.Form):
    contracts = forms.ModelMultipleChoiceField(queryset=BuyerContract.objects.all())
    label = forms.CharField(max_length=255)
    mapping = forms.CharField(max_length=255)
    order = forms.IntegerField(min_value=1)
    deliver = forms.BooleanField(required=False)


class BuyerContractCreateTextFieldForm(BuyerContractCreateFieldsForm):
    base_field = forms.ModelChoiceField(queryset=BaseTextField.objects.all())
    type = forms.ChoiceField(choices=form_constants.TEXT_FIELD_TYPE_CHOICES)


class BuyerContractCreateOptionFieldForm(BuyerContractCreateFieldsForm):
    base_field = forms.ModelChoiceField(queryset=BaseOptionField.objects.all())
    type = forms.ChoiceField(choices=form_constants.OPTION_FIELD_TYPE_CHOICES)


class BuyerContractDeleteFieldsForm(forms.Form):
    contract = forms.ModelChoiceField(queryset=BuyerContract.objects.all())
    fields = forms.ModelMultipleChoiceField(queryset=Field.objects.all())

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