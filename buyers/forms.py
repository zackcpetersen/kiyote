from django.forms import BooleanField, CharField, ChoiceField, Form, IntegerField, ModelChoiceField, \
    ModelMultipleChoiceField
from buyers.models import BuyerContract
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm
from forms import constants as form_constants
from forms.models import BaseTextField, BaseOptionField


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

    # TODO really considering just doing it the simpler way and not
    #  returning an error if the field isn't a part of the buyer contract form.
    #  Could remove the whole init() and just filter in the viewset.
    #  only downside is that it will not return an error if incorrect Field values are passed.
    #  Current setup does not handle all errors I would like

    def __init__(self, *args, **kwargs):
        fields = kwargs.pop('fields', None)
        super(BuyerContractDeleteFieldsForm, self).__init__(*args, **kwargs)
        if fields and type(self.data['contract']) == int and BuyerContract.objects.filter(
                pk=self.data['contract']).exists():
            self.fields['fields'] = ModelMultipleChoiceField(
                queryset=BuyerContract.objects.get(
                    pk=self.data['contract']).form.fields.filter(pk__in=fields))
