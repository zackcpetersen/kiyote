from django.forms import ModelChoiceField
from partners.models import PartnerContract
from caps.forms import CapsForm


class PartnerContractCapsForm(CapsForm):
    partner_contract = ModelChoiceField(queryset=PartnerContract.objects.all())
