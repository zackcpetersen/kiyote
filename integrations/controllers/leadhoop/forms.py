import datetime

from integrations.controllers.leadhoop import constants as leadhoop_constants
from search.forms import SearchEducationForm


class LeadHoopSearchForm(SearchEducationForm):
    def clean_birthdate(self):
        birthdate = self.cleaned_data.get('birthdate')
        today = datetime.datetime.today()
        converted_age = today.year - birthdate.year - (
                (today.month, today.day) < (birthdate.month, birthdate.day))
        self.cleaned_data['age'] = converted_age
        return birthdate

    def clean_education_level(self):
        return leadhoop_constants.LEADHOOP_EDUCATION_LEVEL_MAPPINGS.get(
            self.cleaned_data.get('education_level'))

    def clean_learning_location_preference(self):
        return leadhoop_constants.LEADHOOP_V1_LEARNING_LOCATION_PREFERENCE_MAPPINGS.get(
            self.cleaned_data.get('learning_location_preference'))

    def clean_area_of_interest(self):
        # TODO this has to account for multiple API versions
        return leadhoop_constants.LEADHOOP_AREA_OF_INTEREST_MAPPINGS.get(
            self.cleaned_data.get('area_of_interest'))

    def clean_how_likely_to_enroll(self):
        # TODO this has to account for multiple API versions
        return leadhoop_constants.LEADHOOP_HOW_LIKELY_MAPPINGS.get(
            self.cleaned_data.get('how_likely_to_enroll'))

    def clean_military_status(self):
        # TODO this has to account for multiple API versions
        status = self.cleaned_data.get('military_status')
        if status:
            return leadhoop_constants.LEADHOOP_MILITARY_STATUS_MAPPINGS.get(
                status)

    def clean_start_date(self):
        # TODO this has to account for multiple API versions
        return leadhoop_constants.LEADHOOP_START_DATE_MAPPINGS.get(
            self.cleaned_data.get('start_date'))

    def clean_citizenship(self):
        # TODO this has to account for multiple API versions
        citizenship = self.cleaned_data.get('citizenship')
        if citizenship:
            return leadhoop_constants.LEADHOOP_CITIZENSHIP_MAPPINGS.get(
                citizenship)

    def clean_is_registered_nurse(self):
        # TODO this has to account for multiple API versions
        return leadhoop_constants.LEADHOOP_REGISTERED_NURSE_MAPPINGS.get(
            self.cleaned_data.get('is_registered_nurse'))

    def clean_campaign(self):
        return self.cleaned_data['campaign'].code
