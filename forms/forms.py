from django import forms

from forms import constants as form_constants
from forms import exceptions as form_exceptions
from forms.models import BaseOptionField, BaseTextField, BaseBooleanField, \
    Field, Form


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


class BuyerContractCreateBooleanFieldForm(BuyerContractCreateFieldsForm):
    base_field = forms.ModelChoiceField(
        queryset=BaseBooleanField.objects.all())
    type = forms.ChoiceField(choices=form_constants.BOOLEAN_FIELD_TYPE_CHOICES)


class BuyerContractCreateOptionFieldForm(BuyerContractCreateFieldsForm):
    base_field = forms.ModelChoiceField(queryset=BaseOptionField.objects.all())
    type = forms.ChoiceField(choices=form_constants.OPTION_FIELD_TYPE_CHOICES)


class BuyerContractDeleteFieldsForm(forms.Form):
    form = forms.ModelChoiceField(queryset=Form.objects.all())
    fields = forms.ModelMultipleChoiceField(queryset=Field.objects.all())

    def clean(self):
        if self.cleaned_data.get('fields') and self.cleaned_data.get('form'):
            valid_fields = self.cleaned_data['form'].fields.filter(
                pk__in=self.cleaned_data['fields'].values('pk')).values_list(
                'pk', flat=True)
            fields = self.cleaned_data['fields'].values_list('pk', flat=True)

            invalid_fields = list(set(fields) - set(valid_fields))
            if invalid_fields:
                err = forms.ValidationError(
                    '{} does not have the selected field(s): {}'.format(
                        self.cleaned_data['form'], invalid_fields))
                self.add_error('fields', err)


class UsedBaseFieldForm(forms.Form):
    form = forms.ModelChoiceField(queryset=Form.objects.all())

    def clean(self):
        form = self.cleaned_data.get('form')
        self.cleaned_data['used_fields'] = []
        if hasattr(form, 'buyercontract'):
            buyercontract = self.cleaned_data['form'].buyercontract
            # Fields must be unique for the whole family of buyer contracts
            contracts = buyercontract.get_family()
            # Fields must be unique for only descendant offer contracts
            descendants = buyercontract.get_descendants(include_self=True)
            for contract in descendants:
                for offer_contract in contract.offer_contracts.all():
                    fields = [field.get_type_field.base_field.pk for field in offer_contract.form.fields.filter(
                        hiddenfield__base_field__isnull=False) if
                              offer_contract.form]
                    self.append_fields(offer_contract, fields)
        elif hasattr(form, 'offercontract'):
            contracts = form.offercontract.parent.get_ancestors(include_self=True)
            fields = [field.get_type_field.base_field.pk for field in form.fields.filter(
                hiddenfield__base_field__isnull=False)]
            self.append_fields(form.offercontract, fields)
        elif hasattr(form, 'apiintegrationcontract'):
            contracts = []
            fields = [field.get_type_field.base_field.pk for field in form.fields.all()]
            self.append_fields(form.apiintegrationcontract, fields)
        elif hasattr(form, 'vertical'):
            contracts = []
            fields = [field.get_type_field.base_field.pk for field in form.fields.filter(
                hiddenfield__base_field__isnull=False)]
            self.append_fields(form.vertical, fields)
        else:
            raise form_exceptions.VerticalOrApiOrBuyerOrOfferContractRequiredException(form)

        for contract in contracts:
            if contract.form.fields.exists():
                fields = [field.get_type_field.base_field.pk for field in
                          contract.form.fields.filter(hiddenfield__base_field__isnull=False)]
                self.append_fields(contract, fields)

    def append_fields(self, contract, fields):
        if contract not in [data.get('contract') for data in self.cleaned_data['used_fields']]:
            self.cleaned_data['used_fields'].append({
                'contract': contract,
                'used_fields': fields
            })


class BulkOptionCreateForm(forms.Form):
    base_field = forms.ModelChoiceField(queryset=BaseOptionField.objects.all())
    csv_file = forms.FileField()
