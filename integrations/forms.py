from django import forms

from contracts.forms import ContractUpdateStatusForm
from integrations.models import ApiIntegrationContract


class ApiIntegrationContractStatusForm(ContractUpdateStatusForm):
    contracts = forms.ModelMultipleChoiceField(queryset=ApiIntegrationContract.objects.all())


class ApiIntegrationContractOrderForm(forms.Form):
    contract = forms.ModelChoiceField(queryset=ApiIntegrationContract.objects.all())
    order = forms.IntegerField(min_value=0)
