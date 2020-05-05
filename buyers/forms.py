from django.forms import ModelChoiceField
from buyers.models import BuyerContract
from caps.forms import CapsForm


class BuyerContractCapsForm(CapsForm):
    buyer_contract = ModelChoiceField(queryset=BuyerContract.objects.all())
