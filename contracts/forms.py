from django.forms import BooleanField, ChoiceField, Form, ModelChoiceField, ModelMultipleChoiceField

from buyers.models import BuyerContract
from contracts import constants
from contracts.models import ContractRelation
from caps.forms import CapsForm
from partners.models import PartnerContract


class ContractRelationCapsForm(CapsForm):
    contract_relation = ModelChoiceField(queryset=ContractRelation.objects.all())


class ContractUpdateStatusForm(Form):
    status = ChoiceField(choices=constants.CONTRACT_STATUS_CHOICES)


class BulkUpdateSuppressionsForm(Form):
    buyer_contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all())
    partner_contracts = ModelMultipleChoiceField(queryset=PartnerContract.objects.all())
    suppressed = ChoiceField(choices=[(True, 'True'), (False, 'False')])
