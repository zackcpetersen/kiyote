import datetime

from django import forms

from buyers.models import BuyerContract
from clients.models import Client
from partners.models import PartnerContract


class AnalyticsDateForm(forms.Form):
    start_date = forms.DateField(required=False)
    end_date = forms.DateField(required=False)

    def clean(self):
        today = datetime.datetime.today()
        if not self.data.get('start_date'):
            self.cleaned_data['start_date'] = today
        if not self.data.get('end_date'):
            self.cleaned_data['end_date'] = today + datetime.timedelta(days=1)

    def clean_end_date(self):
        if self.cleaned_data.get('end_date'):
            return self.cleaned_data['end_date'] + datetime.timedelta(days=1)


class ClientAnalyticsForm(AnalyticsDateForm):
    client = forms.ModelChoiceField(queryset=Client.objects.all())


class PartnerContractAnalyticsForm(AnalyticsDateForm):
    partner_contract = forms.ModelChoiceField(queryset=PartnerContract.objects.all())


class BuyerContractAnalyticsForm(AnalyticsDateForm):
    buyer_contract = forms.ModelChoiceField(queryset=BuyerContract.objects.all())
