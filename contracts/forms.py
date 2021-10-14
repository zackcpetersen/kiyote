import datetime
import pytz
from pytz import timezone

from django.db.models import Q
from django.forms import BooleanField, ChoiceField, DateTimeField, \
    Form, ModelChoiceField, ModelMultipleChoiceField, ValidationError

from buyers.models import BuyerContract, OfferContract
from contracts import constants
from contracts.models import ContractRelation
from caps.forms import CapsForm
from partners.models import PartnerContract
from integrations.models import ApiIntegrationContract


class ContractRelationCapsForm(CapsForm):
    contract_relation = ModelChoiceField(queryset=ContractRelation.objects.all())


class ContractUpdateStatusForm(Form):
    status = ChoiceField(choices=constants.CONTRACT_STATUS_CHOICES)


class BulkUpdateSuppressionsForm(Form):
    buyer_contracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all(), required=False)
    partner_contracts = ModelMultipleChoiceField(queryset=PartnerContract.objects.all())
    integration_contracts = ModelMultipleChoiceField(queryset=ApiIntegrationContract.objects.all(), required=False)
    suppressed = BooleanField(required=False)

    def clean(self):
        if not self.cleaned_data.get('buyer_contracts') and not self.cleaned_data.get('integration_contracts'):
            self.add_error('partner_contracts', 'Must pass ONE of [buyer_contracts, integration_contracts]')
        if not self.errors:
            existing = ContractRelation.objects.none()
            for partner in self.cleaned_data['partner_contracts']:
                buyers = Q(buyer_contract__in=self.cleaned_data.get('buyer_contracts'))
                integrations = Q(integration_contract__in=self.cleaned_data.get('integration_contracts'))
                existing |= partner.contract_relations.filter(buyers | integrations)

            self.cleaned_data['existing_relations'] = existing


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


class CopyIntegrationContractSuppressionForm(ContractSuppressionForm):
    source_contract = ModelChoiceField(ApiIntegrationContract.objects.all())
    destination_contracts = ModelMultipleChoiceField(ApiIntegrationContract.objects.all())


class WatchedContractsForm(Form):
    apiintegrationcontracts = ModelMultipleChoiceField(queryset=ApiIntegrationContract.objects.all(), required=False)
    offercontracts = ModelMultipleChoiceField(queryset=OfferContract.objects.all(), required=False)
    buyercontracts = ModelMultipleChoiceField(queryset=BuyerContract.objects.all(), required=False)
    partnercontracts = ModelMultipleChoiceField(queryset=PartnerContract.objects.all(), required=False)


class ScheduleStartForm(Form):
    start = DateTimeField()

    def clean_start(self):
        self.cleaned_data['start'] = self.cleaned_data['start'].replace(tzinfo=timezone('UTC'))
        if self.cleaned_data['start'] >= datetime.datetime.now(tz=pytz.UTC):
            return self.cleaned_data['start']

        err = ValidationError('Start date must be in the future!')
        self.add_error('start', err)
