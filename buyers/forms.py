from django.forms import BooleanField, Form, ModelChoiceField, ModelMultipleChoiceField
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


class BuyerContractFpiForm(Form):
    contract = ModelChoiceField(queryset=BuyerContract.objects.all())
    csv_download = BooleanField(required=False)

    def clean_contract(self):
        contract = self.cleaned_data.get('contract')
        if not self.errors:
            if contract and not contract.offers:
                msg = '{} must have at least one offer contract to generate ' \
                      'an FPI'.format(self.cleaned_data['contract'])
                self.add_error('contract', msg)
        return contract
