from django.forms import Form, ModelChoiceField

from buyers.models import Offer
from partners.models import Campaign


class LeadSubmitForm(Form):
    offer_id = ModelChoiceField(queryset=Offer.objects.all())
    adid = ModelChoiceField(queryset=Campaign.objects.all(),
                            to_field_name='code')

    def clean(self):
        self.cleaned_data['offer'] = self.cleaned_data['offer_id']
        self.cleaned_data['campaign'] = self.cleaned_data['adid']
