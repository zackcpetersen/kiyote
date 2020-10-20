from django.forms import ModelChoiceField, ModelMultipleChoiceField
from buyers.models import BuyerContract
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm, ScheduleStartForm


class BuyerContractCapsForm(CapsForm):
    buyer_contract = ModelChoiceField(queryset=BuyerContract.objects.all())


class BuyerContractStatusForm(ContractUpdateStatusForm):
    contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())


class ScheduleBuyerContractForm(ScheduleStartForm):
    contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())
