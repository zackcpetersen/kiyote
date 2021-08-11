import datetime
import pytz

from django import forms

from buyers.models import BuyerContract
from clients.models import Client
from partners.models import PartnerContract


class BillingDateForm(forms.Form):
    # TODO may need to only take month here instead of any date
    start_date = forms.DateTimeField(required=False)
    end_date = forms.DateTimeField(required=False)
    get_leads = forms.BooleanField(required=False)

    def clean(self):
        today = datetime.datetime.now(tz=pytz.UTC)
        if not self.data.get('start_date'):
            self.cleaned_data['start_date'] = today.replace(day=1)
        if not self.data.get('end_date'):
            start = self.cleaned_data['start_date']
            first_day_next_month = start.replace(month=start.month + 1)
            self.cleaned_data['end_date'] = first_day_next_month
        if self.cleaned_data['start_date'] > self.cleaned_data['end_date']:
            self.add_error('start_date', 'Start date must be before end date')

        self.cleaned_data['start_date'] = self.start_of_day(self.cleaned_data['start_date'])
        self.cleaned_data['end_date'] = self.start_of_day(self.cleaned_data['end_date'])
        self.cleaned_data['export_invoice'] = False

    @staticmethod
    def start_of_day(date_time):
        return date_time.replace(hour=0, minute=0, second=0, microsecond=0)


class ClientBillingForm(BillingDateForm):
    client = forms.ModelChoiceField(queryset=Client.objects.all())


class ExportBillForm(BillingDateForm):
    def clean(self):
        super(ExportBillForm, self).clean()
        self.cleaned_data['export_invoice'] = True
    
    def clean_contracts(self):
        if not self.cleaned_data.get('contracts'):
            return self.add_error('contracts', 'You must include contracts into subclassed ExportBillForm')
        if len(set(self.cleaned_data.get('contracts').values_list('client', flat=True))) > 1:
            return self.add_error('contracts', 'Only contracts for the same client are allowed for a single export')
        return self.cleaned_data['contracts']


class MultiPartnerContractBillingForm(ExportBillForm):
    contracts = forms.ModelMultipleChoiceField(queryset=PartnerContract.objects.all())


class MultiBuyerContractBillingForm(ExportBillForm):
    contracts = forms.ModelMultipleChoiceField(queryset=BuyerContract.objects.all())


class PartnerContractBillingForm(BillingDateForm):
    partner_contract = forms.ModelChoiceField(queryset=PartnerContract.objects.all())


class BuyerContractBillingForm(BillingDateForm):
    buyer_contract = forms.ModelChoiceField(queryset=BuyerContract.objects.all())
