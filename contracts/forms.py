from django.forms import BooleanField, ChoiceField, Form, ModelChoiceField, ModelMultipleChoiceField, ValidationError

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


class CopyBuyerContractSuppressionForm(Form):
    source_contract = ModelChoiceField(BuyerContract.objects.all())
    destination_contracts = ModelMultipleChoiceField(BuyerContract.objects.all())

    def clean_source_contract(self):
        if not self.cleaned_data['source_contract'].partner_contract_relations.exists():
            err = ValidationError('Source Contract does not have existing suppressions!')
            self.add_error('source_contract', err)

        return self.cleaned_data['source_contract']
