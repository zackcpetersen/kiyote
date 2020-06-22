from django.forms import Form, ModelChoiceField

from buyers.models import Offer
from leads.models import DeliveryTransaction, Reason, RegexPieces
from partners.models import Campaign


class LeadSubmitForm(Form):
    offer = ModelChoiceField(queryset=Offer.objects.all())
    campaign = ModelChoiceField(queryset=Campaign.objects.all(),
                                to_field_name='code')
