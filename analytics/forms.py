import datetime
import pytz

from django import forms

from analytics import exceptions as analytics_exceptions
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from leads.models import Lead
from partners.models import Campaign, PartnerContract


class AnalyticsDateForm(forms.Form):
    start_date = forms.DateTimeField(required=False)
    end_date = forms.DateTimeField(required=False)
    csv_download = forms.BooleanField(required=False)

    def clean(self):
        today = datetime.datetime.now(tz=pytz.UTC)
        if not self.data.get('start_date'):
            self.cleaned_data['start_date'] = today
        if not self.data.get('end_date'):
            self.cleaned_data['end_date'] = today + datetime.timedelta(days=1)

        if self.cleaned_data['start_date'] > self.cleaned_data['end_date']:
            self.add_error('start_date', 'Start date must be before end date')

    def clean_end_date(self):
        if self.cleaned_data.get('end_date'):
            return self.cleaned_data['end_date'] + datetime.timedelta(days=1)


class ClientAnalyticsForm(AnalyticsDateForm):
    client = forms.ModelChoiceField(queryset=Client.objects.all())


class PartnerContractAnalyticsForm(AnalyticsDateForm):
    partner_contract = forms.ModelChoiceField(queryset=PartnerContract.objects.all())


class BuyerContractAnalyticsForm(AnalyticsDateForm):
    buyer_contract = forms.ModelChoiceField(queryset=BuyerContract.objects.all())


class LeadAnalyticsForm(AnalyticsDateForm):
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all(),
                                      required=False)
    offer_contract = forms.ModelChoiceField(queryset=OfferContract.objects.all(),
                                            required=False)

    def clean(self):
        super(LeadAnalyticsForm, self).clean()
        campaign = self.cleaned_data.get('campaign')
        offer_contract = self.cleaned_data.get('offer_contract')
        if not campaign and not offer_contract:
            msg = forms.ValidationError(
                'Must pass one of the following: {}'.format(
                    ['campaign', 'offer_contract']))
            self.add_error('campaign', msg)
        if campaign and offer_contract:
            msg = forms.ValidationError(
                'Must only pass ONE of the following: {}'.format(
                    ['campaign', 'offer_contract']))
            self.add_error('campaign', msg)


class LeadSearchForm(forms.Form):
    ids = forms.CharField(max_length=None, required=False)
    emails = forms.CharField(max_length=None, required=False)
    csv_download = forms.BooleanField(required=False)

    def clean_ids(self):
        ids = self.cleaned_data.get('ids')
        if ids:
            values = [id.strip() for id in ids.split(',')]
            leads = Lead.objects.filter(pk__in=values)
            matched = leads.values_list('pk', flat=True)

            invalid_ids = []
            if len(values) > len(matched):
                for id in values:
                    try:
                        int_id = int(id)
                    except ValueError:
                        raise analytics_exceptions.IntegerRequiredException(id)
                    if int_id not in matched:
                        invalid_ids.append(id)
                self.cleaned_data['invalid_ids'] = invalid_ids
            return leads
        return Lead.objects.none()

    def clean_emails(self):
        emails = self.cleaned_data.get('emails')
        if emails:
            values = [email.strip() for email in emails.split(',')]
            leads = Lead.objects.filter(data__email__in=values)
            matched = leads.values_list('data__email', flat=True)

            invalid_emails = []
            if len(values) > len(matched):
                for email in values:
                    if email not in matched:
                        invalid_emails.append(email)
                self.cleaned_data['invalid_emails'] = invalid_emails
            return leads
        return Lead.objects.none()

    def clean(self):
        self.cleaned_data['leads'] = self.cleaned_data.get('emails') | self.cleaned_data.get('ids')
        if self.cleaned_data.get('leads'):
            # Exists because we need start and end date for lead search controller
            lead_dates = self.cleaned_data['leads'].values_list('created_at', flat=True)
            self.cleaned_data['start_date'] = min(lead_dates)
            self.cleaned_data['end_date'] = max(lead_dates)
