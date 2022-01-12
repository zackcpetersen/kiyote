import datetime
import pytz

from django import forms

from billing.models import BaseBillingIntegration, InvoiceBaseModel, Payable, Receivable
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
            if start.month == 12:
                first_day_next_month = start.replace(year=start.year + 1,
                                                     month=(start.month + 1) % 12)
            else:
                first_day_next_month = start.replace(month=(start.month + 1) % 12)
            self.cleaned_data['end_date'] = first_day_next_month
        if self.cleaned_data['start_date'] > self.cleaned_data['end_date']:
            self.add_error('start_date', 'Start date must be before end date')

        self.cleaned_data['start_date'] = self.start_of_day(self.cleaned_data['start_date'])
        self.cleaned_data['end_date'] = self.start_of_day(self.cleaned_data['end_date'])

    @staticmethod
    def start_of_day(date_time):
        return date_time.replace(hour=0, minute=0, second=0, microsecond=0)


class ClientBillingForm(BillingDateForm):
    client = forms.ModelChoiceField(queryset=Client.objects.all())


class PartnerContractBillingForm(BillingDateForm):
    partner_contract = forms.ModelChoiceField(queryset=PartnerContract.objects.all())


class BuyerContractBillingForm(BillingDateForm):
    buyer_contract = forms.ModelChoiceField(queryset=BuyerContract.objects.all())


class DraftInvoiceForm(BillingDateForm):

    def clean_contracts(self):
        contracts = self.cleaned_data.get('contracts')
        if contracts and len(set(contracts.values_list('client', flat=True))) > 1:
            return self.add_error('contracts', 'Only contracts for the same client are allowed to create a draft')
        return contracts


class MultiPartnerContractBillingForm(DraftInvoiceForm):
    contracts = forms.ModelMultipleChoiceField(queryset=PartnerContract.objects.all())


class MultiBuyerContractBillingForm(DraftInvoiceForm):
    contracts = forms.ModelMultipleChoiceField(queryset=BuyerContract.objects.all())


class BillingDraftForm(forms.Form):
    draft = forms.ModelChoiceField(queryset=InvoiceBaseModel.objects.all())

    def clean_draft(self):
        return self.cleaned_data.get('draft').get_invoice_type()


class InvoiceBaseForm(forms.Form):
    integration = forms.ModelChoiceField(queryset=BaseBillingIntegration.objects.all())

    def clean_integration(self):
        return self.cleaned_data['integration'].get_type_integration()


class ReceivableForm(InvoiceBaseForm):
    receivables = forms.ModelMultipleChoiceField(queryset=Receivable.objects.all())

    def clean_receivables(self):
        self.cleaned_data['invoices'] = self.cleaned_data['receivables']
        return self.cleaned_data['receivables']


class PayableForm(InvoiceBaseForm):
    payables = forms.ModelMultipleChoiceField(queryset=Payable.objects.all())

    def clean_payables(self):
        self.cleaned_data['invoices'] = self.cleaned_data['payables']
        return self.cleaned_data['payables']
