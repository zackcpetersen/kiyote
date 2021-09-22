from django import forms

from buyers.models import Offer, OfferContract
from deliveries import models as deliveries_models
from leads import models as lead_models
from partners.models import Campaign
from search.models import ParentSearch


class LeadDirectSubmissionForm(forms.Form):
    offer_contract = forms.ModelChoiceField(queryset=OfferContract.objects.all())
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all(), to_field_name='code')
    email = forms.EmailField()

    def clean_offer_contract(self):
        offer_contract = self.cleaned_data.get('offer_contract')
        self.cleaned_data['offer'] = offer_contract.offer
        return offer_contract

    def custom_clean(self):
        """
        Returning instance ids instead of full instances so data can be serialized into JSON
        """
        return {
            **self.cleaned_data,
            'offer_contract': self.cleaned_data.get('offer_contract').id,
            'campaign': self.cleaned_data.get('campaign').code,
            'offer': self.cleaned_data.get('offer').id}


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

class DeliveryReasonMappingForm(forms.Form):
    reason = forms.ModelChoiceField(lead_models.Reason.objects.all())
    delivery = forms.ModelChoiceField()

    # is this where I create RegexPieces?

    # return serialized ReasonMapping