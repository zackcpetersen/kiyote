from django.forms import Form, ModelChoiceField, ModelMultipleChoiceField, \
    BooleanField
from partners.models import PartnerContract, CampaignCodeAlternateId
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm, ScheduleStartForm


class PartnerContractCapsForm(CapsForm):
    partner_contract = ModelChoiceField(queryset=PartnerContract.objects.all())


class PartnerContractStatusForm(ContractUpdateStatusForm):
    contracts = ModelMultipleChoiceField(queryset=PartnerContract.objects.all())


class SchedulePartnerContractForm(ScheduleStartForm):
    contracts = ModelMultipleChoiceField(queryset=PartnerContract.objects.all())


class AlternateIdStatusForm(Form):
    alternate_id = ModelChoiceField(queryset=CampaignCodeAlternateId.objects.all())
    enabled = BooleanField(required=False)
