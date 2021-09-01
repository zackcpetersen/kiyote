from django import forms

from integrations.controllers.leadcurrent import constants as leadcurrent_constants
from search.forms import SearchEducationForm


class LeadCurrentSearchForm(SearchEducationForm):
    # Below fields are already validated, just need to pass them as strings now
    postal_code = forms.CharField(max_length=255)
    city = forms.CharField(max_length=255)
    state = forms.CharField(max_length=255)
    referrer_url = forms.CharField(max_length=255)

    def clean_area_of_interest(self):
        return leadcurrent_constants.LEAD_CURRENT_AREA_OF_INTEREST_MAPPINGS.get(
            self.cleaned_data.get('area_of_interest'))

    def clean_birthdate(self):
        birthdate = self.cleaned_data.get('birthdate')
        return birthdate.strftime('%Y-%m-%d')

    def clean_education_level(self):
        return leadcurrent_constants.LEAD_CURRENT_EDUCATION_LEVEL_MAPPINGS.get(
            self.cleaned_data.get('education_level'))

    def clean_military_status(self):
        return leadcurrent_constants.LEAD_CURRENT_MILITARY_STATUS_MAPPINGS.get(
            self.cleaned_data.get('military_status'))

    def clean_start_date(self):
        return leadcurrent_constants.LEAD_CURRENT_START_DATE_MAPPINGS.get(
            self.cleaned_data.get('start_date'))
