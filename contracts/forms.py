from django.forms import ModelChoiceField
from contracts.models import ContractRelation
from caps.forms import CapsForm


class ContractRelationCapsForm(CapsForm):
    contract_relation = ModelChoiceField(queryset=ContractRelation.objects.all())
