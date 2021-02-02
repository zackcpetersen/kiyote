import datetime

from django import forms

from buyers.models import BuyerContract
from clients.models import Client
from leads.models import Lead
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


class LeadSearchForm(forms.Form):
    ids = forms.ModelMultipleChoiceField(queryset=Lead.objects.all(), required=False)
    emails = forms.CharField(max_length=None, required=False)

    def clean_ids(self):
        return self.cleaned_data['ids'] if self.cleaned_data[
            'ids'] else Lead.objects.none()

    def clean_emails(self):
        emails = self.cleaned_data.get('emails')
        if emails:
            values = [email.strip() for email in emails.split(',')]
            return Lead.objects.filter(data__email__in=values)
        return Lead.objects.none()

    def clean(self):
        self.cleaned_data['leads'] = self.cleaned_data['emails'] | self.cleaned_data['ids']
