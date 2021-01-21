import datetime

from django import forms

from buyers.models import BuyerContract
from partners.models import PartnerContract


class AnalyticsForm(forms.Form):
    start_date = forms.DateField()
    end_date = forms.DateField()
    # buyers = forms.ModelMultipleChoiceField(queryset=BuyerContract.objects.all(), required=False)
    # partners = forms.ModelMultipleChoiceField(queryset=PartnerContract.objects.all(), required=False)

    def clean_end_date(self):
        return self.cleaned_data['end_date'] + datetime.timedelta(days=1)
