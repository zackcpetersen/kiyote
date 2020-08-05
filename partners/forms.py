from django.forms import ModelChoiceField, ModelMultipleChoiceField
from partners.models import PartnerContract
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm


class PartnerContractCapsForm(CapsForm):
    partner_contract = ModelChoiceField(queryset=PartnerContract.objects.all())


class PartnerContractUpdateStatusForm(ContractUpdateStatusForm):
    partner_contracts = ModelMultipleChoiceField(queryset=PartnerContract.objects.all())
