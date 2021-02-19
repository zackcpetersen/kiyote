from django.forms import ModelChoiceField, ModelMultipleChoiceField
from buyers.models import BuyerContract, OfferContract
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm, ScheduleStartForm


class BuyerContractCapsForm(CapsForm):
    buyer_contract = ModelChoiceField(queryset=BuyerContract.objects.all())


class OfferContractCapsForm(CapsForm):
    offer_contract = ModelChoiceField(queryset=OfferContract.objects.all())


class BuyerContractStatusForm(ContractUpdateStatusForm):
    contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())


class ScheduleBuyerContractForm(ScheduleStartForm):
    contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())


class OfferContractStatusForm(ContractUpdateStatusForm):
    contracts = ModelMultipleChoiceField(queryset=OfferContract.objects.all())


class ScheduleOfferContractForm(ScheduleStartForm):
    contracts = ModelMultipleChoiceField(queryset=OfferContract.objects.all())
