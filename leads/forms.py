from django import forms

from buyers.models import Offer
from partners.models import Campaign
from search.models import ParentSearch


# class LeadSubmitForm(Form):
#     # TODO need to handle host and post separately still
#     offer_id = ModelChoiceField(queryset=Offer.objects.all())
#     adid = ModelChoiceField(queryset=Campaign.objects.all(),
#                             to_field_name='code')
#
#     def clean(self):
#         self.cleaned_data['offer'] = self.cleaned_data['offer_id']
#         self.cleaned_data['campaign'] = self.cleaned_data['adid']

class LeadSubmitForm(forms.Form):
    search_id = forms.ModelChoiceField(ParentSearch.objects.all())
    offer_hash = forms.CharField(max_length=255)

    def clean_offer_hash(self):
        offer_hash = self.data.get('offer_hash')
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
        return self.data['offer_hash']
