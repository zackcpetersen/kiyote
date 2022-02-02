from django import forms
from django.forms.utils import ErrorDict
from django.http import QueryDict

from buyers.models import Offer, OfferContract
from deliveries.models import BaseDelivery
from leads import constants as lead_constants
from leads import models as lead_models
from locations import constants as location_constants
from locations.models import Location
from partners.models import Campaign
from search.models import ParentSearch


class LeadDirectSubmissionForm(forms.Form):
    offer_contract = forms.ModelChoiceField(queryset=OfferContract.objects.all(),
                                            label='Offer Contract')
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all(),
                                      to_field_name='code', label='Campaign')
    email = forms.EmailField(label='Email')
    postal_code = forms.ModelMultipleChoiceField(queryset=Location.objects.filter(
        scope=location_constants.SCOPE_POSTAL_CODE), to_field_name='code',
        label='Postal Code')

    def clean_offer_contract(self):
        offer_contract = self.cleaned_data.get('offer_contract')
        self.cleaned_data['offer'] = offer_contract.offer
        return offer_contract

    def clean_postal_code(self):
        return self.cleaned_data.get('postal_code').first()

    def custom_clean(self):
        """
        Returning instance ids instead of full instances so data can be serialized into JSON
        """
        raw_data = self.data.dict() if isinstance(self.data, QueryDict) else self.data
        return {
            **raw_data,
            **self.cleaned_data,
            'offer_contract': self.cleaned_data.get('offer_contract').id,
            'campaign': self.cleaned_data.get('campaign').code,
            'offer': self.cleaned_data.get('offer').id,
            'postal_code': self.cleaned_data.get('postal_code').code}


class LeadSubmitForm(forms.Form):
    search_id = forms.ModelChoiceField(ParentSearch.objects.all())
    offer_hash = forms.CharField(max_length=255)

    def clean_offer_hash(self):
        offer_hash = self.data.get('offer_hash')
        if isinstance(offer_hash, int):
            offer_hash = str(offer_hash)
        parent_search = self.cleaned_data['search_id']
        internal_search = parent_search.internal_searches.filter(
            offer_hashes__icontains=offer_hash)
        external_search = parent_search.integration_searches.filter(
            offer_hashes__icontains=offer_hash)
        if internal_search:
            offer_id = internal_search.first().offer_hashes.get(offer_hash)
            self.cleaned_data['offer'] = Offer.objects.get(pk=offer_id)
        elif external_search:
            self.cleaned_data['external_search'] = external_search.first().get_search_integration_type
        else:
            self.add_error('offer_hash', 'Offer hash not found - check the search_id and try again!')
        return offer_hash

    def custom_clean(self):
        """
        Returning instance ids instead of full instances so data can be serialized into JSON
        """
        custom_clean_data = {**self.cleaned_data,
                             'search_id': self.cleaned_data.get('search_id').id}
        if self.cleaned_data.get('offer'):
            custom_clean_data['offer'] = self.cleaned_data.get('offer').id
        if self.cleaned_data.get('external_search'):
            custom_clean_data['external_search'] = self.cleaned_data.get('external_search').id

        return custom_clean_data


class RestartStagesForm(forms.Form):
    lead = forms.ModelChoiceField(queryset=lead_models.Lead.objects.all())
    transactions = forms.ModelMultipleChoiceField(queryset=lead_models.Transaction.objects.all(), required=False)
    types = forms.MultipleChoiceField(choices=lead_constants.TRANSACTION_TYPE_CHOICES, required=False)

    def clean_types(self):
        types = self.cleaned_data.get('types')
        if types:
            return [stage for stage in lead_constants.INTERNAL_STAGE_ORDER if stage[1] in types]

    def clean(self):
        stages_to_run = []
        transactions = self.cleaned_data.get('transactions')
        types = self.cleaned_data.get('types')
        if transactions:
            transactions = transactions.filter(
                status__in=[lead_constants.TRANSACTION_STATUS_FAILED, lead_constants.TRANSACTION_STATUS_SKIPPED])
            for transaction in transactions:
                for stage in lead_constants.INTERNAL_STAGE_ORDER:
                    if transaction.type in stage:
                        stages_to_run.append(stage)
        elif types:  # see if synchronous stages all passed, restart passed stage types if so
            async_stages = [stage[1] for stage in lead_constants.INTERNAL_ASYNCHRONOUS_ORDER]
            existing_synchronous_transactions = self.cleaned_data.get(
                'lead').transaction_set.exclude(type__in=async_stages)
            successful_synchronous_transactions = existing_synchronous_transactions.filter(
                status=lead_constants.TRANSACTION_STATUS_SUCCESS)
            if existing_synchronous_transactions.count() == successful_synchronous_transactions.count():
                stages_to_run += types
        else:
            self.add_error('transactions', 'Must pass either transaction or types to restart stages')

        self.cleaned_data['stages'] = sorted(stages_to_run, key=lambda x: x[0])


class ReasonMappingRegexPieceForm(forms.Form):
    reason = forms.ModelChoiceField(queryset=lead_models.Reason.objects.all())
    base_delivery = forms.ModelChoiceField(queryset=BaseDelivery.objects.all())
    regex = forms.JSONField()

    def clean(self):
        regex_pieces = self.data.get('regex')
        bulk_create_pieces = []
        form_errors = []
        for regex_piece in regex_pieces:
            if isinstance(regex_piece, dict):
                regex_form = RegexPieceForm(regex_piece)
                if regex_form.is_valid():
                    bulk_create_pieces.append(lead_models.RegexPiece(regex_type=regex_piece['regex_type'],
                                                                     regex_pattern=regex_piece['regex_pattern'],
                                                                     order=regex_piece['order']))
                else:
                    form_errors.append(self.format_form_errors(regex_form.errors))
            else:
                self.add_error('regex', 'regex_pieces must be a list of dictionaries')
        if form_errors:
            self.add_error('regex', form_errors)

        if not self.errors:
            self.cleaned_data['regex_pieces'] = bulk_create_pieces

    @staticmethod
    def format_form_errors(errors):
        if errors and isinstance(errors, ErrorDict):
            return [[key, val] for key, val in errors.items()]


class RegexPieceForm(forms.ModelForm):
    reason_mapping = forms.ModelChoiceField(queryset=lead_models.ReasonMapping.objects.all(), required=False)

    class Meta:
        model = lead_models.RegexPiece
        fields = "__all__"


class LookupByPhoneForm(forms.Form):
    phone = forms.CharField(max_length=12, min_length=7, required=True)

    def clean_phone(self):
        try:
            converted = int(self.cleaned_data['phone'])
            return converted
        except ValueError:
            self.add_error('phone', 'Invalid Phone Number Value {}'.format(self.cleaned_data['phone']))
