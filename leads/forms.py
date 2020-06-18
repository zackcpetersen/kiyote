from django.forms import Form, ModelChoiceField, CharField

from buyers.models import Offer
from leads.models import DeliveryTransaction, Reason
from partners.models import Campaign


class LeadSubmitForm(Form):
    offer = ModelChoiceField(queryset=Offer.objects.all())
    campaign = ModelChoiceField(queryset=Campaign.objects.all(),
                                to_field_name='code')


class ReasonMappingForm(Form):
    delivery = ModelChoiceField(queryset=DeliveryTransaction.objects.all())  # this may need to be filtered to only include deliveries with associated lead
    reason = ModelChoiceField(queryset=Reason.objects.all())
    regex = CharField(max_length=255)
