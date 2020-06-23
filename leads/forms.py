from django.forms import Form, ModelChoiceField

from buyers.models import Offer
from partners.models import Campaign


class LeadSubmitForm(Form):
    offer = ModelChoiceField(queryset=Offer.objects.all())
    campaign = ModelChoiceField(queryset=Campaign.objects.all(),
                                to_field_name='code')
