from django.forms import ChoiceField, Form, ModelChoiceField

from contracts import constants
from contracts.models import ContractRelation
from caps.forms import CapsForm


class ContractRelationCapsForm(CapsForm):
    contract_relation = ModelChoiceField(queryset=ContractRelation.objects.all())


class ContractUpdateStatusForm(Form):
    status = ChoiceField(choices=constants.CONTRACT_STATUS_CHOICES)
