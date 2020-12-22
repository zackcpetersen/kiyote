from django import forms

from buyers.models import BuyerContract
from partners.models import PartnerContract


class AnalyticsForm(forms.Form):
    from datetime import date
    start_date = forms.DateField()
    end_date = forms.DateField()
    buyers = forms.ModelMultipleChoiceField(queryset=BuyerContract.objects.all(), required=False)
    partners = forms.ModelMultipleChoiceField(queryset=PartnerContract.objects.all(), required=False)
