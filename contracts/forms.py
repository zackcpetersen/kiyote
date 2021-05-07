import datetime
import pytz
from pytz import timezone

from django.forms import BooleanField, ChoiceField, DateTimeField, \
    Form, ModelChoiceField, ModelMultipleChoiceField, ValidationError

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
    suppressed = BooleanField(required=False)


class ContractSuppressionForm(Form):
    def clean_source_contract(self):
        if not self.cleaned_data['source_contract'].contract_relations.exists():
            err = ValidationError('Source Contract does not have any existing suppressions!')
            self.add_error('source_contract', err)
        return self.cleaned_data['source_contract']


class CopyBuyerContractSuppressionForm(ContractSuppressionForm):
    source_contract = ModelChoiceField(BuyerContract.objects.all())
    destination_contracts = ModelMultipleChoiceField(BuyerContract.objects.all())


class CopyPartnerContractSuppressionForm(ContractSuppressionForm):
    source_contract = ModelChoiceField(PartnerContract.objects.all())
    destination_contracts = ModelMultipleChoiceField(PartnerContract.objects.all())


class ScheduleStartForm(Form):
    start = DateTimeField()

    def clean_start(self):
        self.cleaned_data['start'] = self.cleaned_data['start'].replace(tzinfo=timezone('UTC'))
        if self.cleaned_data['start'] >= datetime.datetime.now(tz=pytz.UTC):
            return self.cleaned_data['start']

        err = ValidationError('Start date must be in the future!')
        self.add_error('start', err)
