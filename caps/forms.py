from django.forms import Form, ModelChoiceField

from caps.models import Caps
from buyers.models import BuyerContract


class CapsForm(Form):
    buyer_contract = ModelChoiceField(queryset=BuyerContract.objects.all())
