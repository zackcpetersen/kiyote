from django.forms import BooleanField, Form, ModelChoiceField, ModelMultipleChoiceField
from buyers.models import BuyerContract, Offer, OfferContract
from buyers import exceptions as buyer_exceptions
from caps.forms import CapsForm
from contracts.forms import ContractUpdateStatusForm, ScheduleStartForm
from products.models.core_models import Product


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
            descendant_contracts = contract.get_descendants(
                include_self=True).filter(offer_contracts__isnull=False)
            if not descendant_contracts.exists():
                msg = '{} must have at least one offer contract or descendant ' \
                      'offer contract to generate an FPI'.format(contract)
                self.add_error('contract', msg)
            self.cleaned_data['descendant_contracts'] = descendant_contracts.distinct()
        return contract


class BuyerProductOfferContractForm(Form):
    buyer_contract = ModelChoiceField(queryset=BuyerContract.objects.all(), required=False)
    product = ModelChoiceField(queryset=Product.objects.all(), required=False)

    def clean(self):
        buyer_contract = self.cleaned_data.get('buyer_contract')
        product = self.cleaned_data.get('product')
        if (buyer_contract and product) or not (buyer_contract or product) or self.errors:
            raise buyer_exceptions.BuyerProductRequiredException

    def clean_buyer_contract(self):
        buyer_contract = self.cleaned_data.get('buyer_contract')
        if buyer_contract:
            self.cleaned_data['offer_contracts'] = buyer_contract.offer_contracts.all()
        return buyer_contract

    def clean_product(self):
        product = self.cleaned_data.get('product')
        if product:
            self.cleaned_data['offer_contracts'] = OfferContract.objects.filter(offer__in=product.offer_set.all())
        return product
