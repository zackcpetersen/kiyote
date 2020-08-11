from django.forms import Form, ModelChoiceField, ModelMultipleChoiceField
from buyers.models import BuyerContract
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm


class BuyerContractCapsForm(CapsForm):
    buyer_contract = ModelChoiceField(queryset=BuyerContract.objects.all())


class BuyerContractStatusForm(ContractUpdateStatusForm):
    contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())


class BuyerContractFieldsForm(Form):
    contract = ModelChoiceField(queryset=BuyerContract.objects.all())

    def __init__(self, *args, **kwargs):
        fields = kwargs.pop('fields', None)
        super(BuyerContractFieldsForm, self).__init__(*args, **kwargs)
        if fields and type(self.data['contract']) == int and BuyerContract.objects.filter(
                pk=self.data['contract']).exists():
            self.fields['fields'] = ModelMultipleChoiceField(
                queryset=BuyerContract.objects.get(
                    pk=self.data['contract']).form.fields.filter(pk__in=fields))
