import datetime

from django import forms

from integrations.controllers.leadhoop import constants as leadhoop_constants
from search.forms import SearchEducationForm


class LeadHoopSearchForm(SearchEducationForm):
    # Below fields are already validated, just need to pass them as strings now
    postal_code = forms.CharField(max_length=255)
    city = forms.CharField(max_length=255)
    state = forms.CharField(max_length=255)
    optin_leadid = forms.CharField(max_length=255)

    def contract_version(self):
        if hasattr(self, 'contract'):
            return self.contract.apiintegration.integration_type.version
        return None

    def clean_birthdate(self):
        birthdate = self.cleaned_data.get('birthdate')
        today = datetime.datetime.today()
        converted_age = today.year - birthdate.year - (
                (today.month, today.day) < (birthdate.month, birthdate.day))
        self.cleaned_data['age'] = converted_age
        return birthdate.strftime('%Y-%m-%d')

    def clean_education_level(self):
        return leadhoop_constants.LEADHOOP_EDUCATION_LEVEL_MAPPINGS.get(
            self.cleaned_data.get('education_level'))

    def clean_learning_location_preference(self):
        return leadhoop_constants.LEADHOOP_V1_LEARNING_LOCATION_PREFERENCE_MAPPINGS.get(
            self.cleaned_data.get('learning_location_preference'))

    def clean_area_of_interest(self):
        if self.contract_version() == leadhoop_constants.LEADHOOP_API_V1:
            mapping = leadhoop_constants.LEADHOOP_V1_AREA_OF_INTEREST_MAPPINGS
        else:
            mapping = leadhoop_constants.LEADHOOP_AREA_OF_INTEREST_MAPPINGS
        return mapping.get(self.cleaned_data.get('area_of_interest'))

    def clean_how_likely_to_enroll(self):
        if self.contract_version() == leadhoop_constants.LEADHOOP_API_V1:
            mapping = leadhoop_constants.LEADHOOP_V1_HOW_LIKELY_MAPPINGS
        else:
            mapping = leadhoop_constants.LEADHOOP_HOW_LIKELY_MAPPINGS
        return mapping.get(self.cleaned_data.get('how_likely_to_enroll'))

    def clean_military_status(self):
        status = self.cleaned_data.get('military_status')
        if status:
            if self.contract_version() == leadhoop_constants.LEADHOOP_API_V1:
                mapping = leadhoop_constants.LEADHOOP_V1_MILITARY_STATUS_MAPPINGS
            else:
                mapping = leadhoop_constants.LEADHOOP_MILITARY_STATUS_MAPPINGS
            return mapping.get(status)

    def clean_start_date(self):
        if self.contract_version() == leadhoop_constants.LEADHOOP_API_V1:
            mapping = leadhoop_constants.LEADHOOP_V1_START_DATE_MAPPINGS
        else:
            mapping = leadhoop_constants.LEADHOOP_START_DATE_MAPPINGS
        return mapping.get(self.cleaned_data.get('start_date'))

    def clean_citizenship(self):
        citizenship = self.cleaned_data.get('citizenship')
        if citizenship:
            if self.contract_version() == leadhoop_constants.LEADHOOP_API_V1:
                mapping = leadhoop_constants.LEADHOOP_V1_CITIZENSHIP_MAPPINGS
            else:
                mapping = leadhoop_constants.LEADHOOP_CITIZENSHIP_MAPPINGS
            return mapping.get(citizenship)

    def clean_is_registered_nurse(self):
        if self.contract_version() == leadhoop_constants.LEADHOOP_API_V1:
            mapping = leadhoop_constants.LEADHOOP_V1_REGISTERED_NURSE_MAPPINGS
        else:
            mapping = leadhoop_constants.LEADHOOP_REGISTERED_NURSE_MAPPINGS
        return mapping.get(self.cleaned_data.get('is_registered_nurse'))
