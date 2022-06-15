from decimal import Decimal, InvalidOperation

from django import forms
from django.forms.utils import ErrorDict
from django.http import QueryDict

from buyers.models import Offer, OfferContract
from contracts.constants import STATUS_ACTIVE
from deliveries.models import BaseDelivery
from django.db import models
from integrations.models import ApiIntegrationContract
from leads import constants as lead_constants
from leads import models as lead_models
from locations import constants as location_constants
from locations.models import Location
from partners.models import Campaign
from search.models import ParentSearch


class LeadDirectSubmissionForm(forms.Form):
    offer_contract = forms.ModelChoiceField(
        queryset=OfferContract.objects.filter(status=STATUS_ACTIVE, parent__status=STATUS_ACTIVE),
        label='Offer Contract')
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.filter(contract__status=STATUS_ACTIVE),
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


class FormattedOfferForm(forms.Form):
    offer_contract = forms.ModelChoiceField(queryset=OfferContract.objects.filter(status=STATUS_ACTIVE))

    def clean_offer_contract(self):
        offer_contract = self.cleaned_data['offer_contract']
        self.cleaned_data['offer'] = Offer.objects.filter(pk=offer_contract.offer.pk)
        return offer_contract


class RestartStagesForm(forms.Form):
    lead = forms.ModelChoiceField(queryset=lead_models.Lead.objects.all())
    transactions = forms.ModelMultipleChoiceField(queryset=lead_models.Transaction.objects.all(), required=False)
    types = forms.MultipleChoiceField(choices=lead_constants.TRANSACTION_TYPE_CHOICES, required=False)

    def clean_types(self):
        # run restart stages w/out a transaction, usually kicked off at delivery stage
        types = self.cleaned_data.get('types')
        if types:
            return self.get_stages(types, chain=True)

    def clean_transactions(self):
        transactions = self.cleaned_data.get('transactions')
        if transactions:
            group_uuid = transactions.first().group_uuid
            transaction_group = lead_models.Transaction.objects.filter(
                status__in=[
                    lead_constants.TRANSACTION_STATUS_FAILED,
                    lead_constants.TRANSACTION_STATUS_SKIPPED],
                group_uuid=group_uuid)
            return transaction_group

    def clean(self):
        transactions = self.cleaned_data.get('transactions')
        types = self.cleaned_data.get('types')
        if transactions:  # re-run all failed transactions, continue to chain async stages
            transaction_types = transactions.values_list('type', flat=True)
            synchronous_stages = self.get_stages(transaction_types)
            async_stages = self.get_stages(transaction_types, chain=True)
        elif types:  # should only start async stages
            synchronous_stages = []
            async_stages = [stage[1] for stage in lead_constants.INTERNAL_ASYNCHRONOUS_ORDER]
            if self.successful_transactions_by_group(async_stages):
                async_stages = types
            else:
                self.add_error('types', 'All transactions up to deliveries must be successful to continue')
        else:
            raise forms.ValidationError('Must pass either transaction or types to restart stages')

        self.cleaned_data['synchronous_stages'] = self.sort_stages(synchronous_stages)
        self.cleaned_data['async_stages'] = self.sort_stages(async_stages)

    def successful_transactions_by_group(self, async_stages):
        """
        Check if all transactions from most recent group_uuid were successful
        """
        all_lead_transactions = self.cleaned_data.get('lead').transaction_set.all()
        group_uuid = all_lead_transactions.last().group_uuid
        existing_synchronous_transactions = all_lead_transactions.filter(
            group_uuid=group_uuid).exclude(type__in=async_stages)
        successful_synchronous_transactions = existing_synchronous_transactions.filter(
            status=lead_constants.TRANSACTION_STATUS_SUCCESS)

        return bool(existing_synchronous_transactions.count() == successful_synchronous_transactions.count())

    @staticmethod
    def get_stages(types, chain=False):
        possible_stages = lead_constants.INTERNAL_SYNCHRONOUS_ORDER
        if chain:
            possible_stages = lead_constants.INTERNAL_ASYNCHRONOUS_ORDER
        return [stage for stage in possible_stages if stage[1] in types]

    @staticmethod
    def sort_stages(stages):
        return sorted(stages, key=lambda x: x[0])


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
    fusion_file_id = forms.IntegerField(required=False)

    def clean_phone(self):
        try:
            converted = int(self.cleaned_data['phone'])
            return converted
        except ValueError:
            self.add_error('phone', 'Invalid Phone Number Value {}'.format(self.cleaned_data['phone']))


class BulkUpdateLeadsForm(forms.Form):
    leads = forms.ModelMultipleChoiceField(queryset=lead_models.Lead.objects.all())
    field = forms.ChoiceField(choices=lead_constants.ALLOWED_BULK_UPDATE_LEAD_FIELDS)
    value = forms.CharField(max_length=255)

    def clean_value(self):
        field = self.cleaned_data.get('field')
        value = self.cleaned_data.get('value')
        try:
            if field == 'offer':
                value = Offer.objects.get(id=value)
            elif field == 'campaign':
                value = Campaign.objects.get(id=value)
            elif field == 'api_contract':
                value = ApiIntegrationContract.objects.get(id=value)
            elif field == 'revenue':
                value = Decimal(value)
            return value
        except ValueError:
            self.add_error('value', 'Field: `{}` expects an id but got value: `{}`'.format(field, value))
        except models.ObjectDoesNotExist:
            self.add_error('value', 'A {} with that id does not exist'.format(field))
        except InvalidOperation:
            self.add_error('value', 'Value: `{}` for field {}, needs to be a number.'.format(value, field))
