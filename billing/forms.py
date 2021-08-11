import datetime
import pytz

from django import forms

from buyers.models import BuyerContract
from clients.models import Client
from partners.models import PartnerContract


class BillingDateForm(forms.Form):
    start_date = forms.DateTimeField(required=False)
    end_date = forms.DateTimeField(required=False)
    get_leads = forms.BooleanField(required=False)
    export_invoice = forms.BooleanField(required=False)

    def clean(self):
        today = datetime.datetime.now(tz=pytz.UTC)
        if not self.data.get('start_date'):
            self.cleaned_data['start_date'] = today.replace(day=1)
        if not self.data.get('end_date'):
            # TODO test this returns the last day of the month
            start = self.cleaned_data['start_date']
            first_day_next_month = start.replace(month=start.month + 1)
            self.cleaned_data['end_date'] = first_day_next_month
        if self.cleaned_data['start_date'] > self.cleaned_data['end_date']:
            self.add_error('start_date', 'Start date must be before end date')

        self.cleaned_data['start_date'] = self.start_of_day(self.cleaned_data['start_date'])
        self.cleaned_data['end_date'] = self.start_of_day(self.cleaned_data['end_date'])

    def clean_export_invoice(self):
        """
        We cannot do invoices for Clients, which is the only
        view that uses the base BillingDateForm for validation
        """
        if self.__class__.__name__ == 'BillingDateForm':
            return False
        return self.cleaned_data['export_invoice']

    @staticmethod
    def start_of_day(date_time):
        return date_time.replace(hour=0, minute=0, second=0, microsecond=0)


class ClientBillingForm(BillingDateForm):
    client = forms.ModelChoiceField(queryset=Client.objects.all())


class PartnerContractBillingForm(BillingDateForm):
    partner_contract = forms.ModelChoiceField(queryset=PartnerContract.objects.all())


class BuyerContractBillingForm(BillingDateForm):
    buyer_contract = forms.ModelChoiceField(queryset=BuyerContract.objects.all())
