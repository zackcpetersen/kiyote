from django.forms import Form, ModelChoiceField, DateField, IntegerField

from buyers.models import BuyerContract
from contracts.models import ContractRelation
from partners.models import PartnerContract


class CapsForm(Form):
    # NEEDS TESTING
    buyer_contract = ModelChoiceField(
        queryset=BuyerContract.objects.all(), required=False)
    partner_contract = ModelChoiceField(
        queryset=PartnerContract.objects.all(), required=False)
    contract_relation = ModelChoiceField(
        queryset=ContractRelation.objects.all(), required=False)
    # NEEDS TESTING
    date = DateField(required=False)
    months = IntegerField(required=False, min_value=1)
