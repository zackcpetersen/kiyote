from django.forms import Form, ModelChoiceField, CharField

from buyers.models import Offer
from leads.models import DeliveryTransaction, Reason, RegexPieces
from partners.models import Campaign


class LeadSubmitForm(Form):
    offer = ModelChoiceField(queryset=Offer.objects.all())
    campaign = ModelChoiceField(queryset=Campaign.objects.all(),
                                to_field_name='code')


class ReasonMappingForm(Form):
    # TODO need to hook this in still
    delivery = ModelChoiceField(queryset=DeliveryTransaction.objects.all())
    reason = ModelChoiceField(queryset=Reason.objects.all())
    regex = ModelChoiceField(queryset=RegexPieces.objects.all())
