import copy

from django import forms
from django.core.validators import RegexValidator

from buyers.models import Offer
from contracts.models import Vertical
from forms.models import BaseField
from locations import constants as location_constants
from locations.models import Location
from partners.models import Campaign
from search import constants as search_constants


class SearchForm(forms.Form):
    email = forms.EmailField(max_length=255)
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all(),
                                      to_field_name='code')
    vertical = forms.ModelChoiceField(queryset=Vertical.objects.all(), to_field_name='name')
    exclude_sister_brands_by_offer_id = forms.ModelMultipleChoiceField(
        queryset=Offer.objects.all(), required=False)
    leadidtoken = forms.CharField(max_length=255, required=False)  # todo may be required
    ip_address = forms.CharField(max_length=39, required=False)

    def __init__(self, *args, **kwargs):
        # contract is passed into form from search aggregator -
        # gives access to api versions and other relevant data
        if kwargs.get('contract'):
            self.contract = kwargs.pop('contract')
        super(SearchForm, self).__init__(*args, **kwargs)
        self.generate_base_fields(kwargs.get('data'))

    def custom_clean(self):
        # Override if vertical form data needs to return
        # JSON serializable values instead of model instances
        return self.cleaned_data

    def generate_base_fields(self, data):
        for key, val in data.items():
            # do not generate fields for fields defined explicitly in this form
            if key not in self.fields.keys():
                try:
                    base_field = BaseField.objects.get(name=key)
                    base_type_field = base_field.get_base_type_field
                    if base_type_field:
                        self.fields[key] = base_type_field.generate()
                except BaseField.DoesNotExist:
                    pass


class SearchEducationForm(SearchForm):
    first_name = forms.CharField(max_length=255, validators=[RegexValidator(
        regex=r"^[a-zA-Z]+(([\\'\\,\\.\\-][a-zA-Z])?[a-zA-Z' ']*)*$",
        message="Please enter your name without symbols (such as '.')")])
    last_name = forms.CharField(max_length=255, validators=[RegexValidator(
        regex=r"^[a-zA-Z]+(([\\'\\,\\.\\-][a-zA-Z])?[a-zA-Z' ']*)*$",
        message="Please enter your name without symbols (such as '.')")])
    phone = forms.CharField(max_length=12, validators=[RegexValidator(
            regex=r'^1?(?:\(\d{3}\)|\d{3}-?)\d{3}-?\d{4}$',
            message='Enter a valid phone number in the following format 1231231234')])
    address = forms.CharField(min_length=5, max_length=100, validators=[RegexValidator(
            regex=r'^(\d+) ?([A-Za-z](?= ))? (.*?) ([^ ]+?) ?((?<= )\d*)?$',
            message='Enter a valid address in the following formats: '
                    '123 Test Ln, 123 W 200 N, 123 Test Ln Apt/Ste 204')])
    # postal_code = forms.ModelChoiceField(queryset=Location.objects.filter(
    #     scope=location_constants.SCOPE_POSTAL_CODE), to_field_name='code')
    # city = forms.ModelMultipleChoiceField(queryset=Location.objects.filter(
    #     scope=location_constants.SCOPE_CITY), to_field_name='code')
    # state = forms.ModelChoiceField(
    #     queryset=Location.objects.filter(scope=location_constants.SCOPE_REGION),
    #     to_field_name='code')
    postal_code = forms.CharField(max_length=255)
    city = forms.CharField(max_length=255)
    state = forms.CharField(max_length=255)
    education_level = forms.ChoiceField(choices=search_constants.EDUCATION_LEVEL)
    is_registered_nurse = forms.BooleanField(required=False, initial=False,
                                             label='Are you a registered nurse?')
    is_cna = forms.BooleanField(required=False, initial=False,
                                label='Are you a certified nursing assistant (CNA)?')
    hs_grad_year = forms.ChoiceField(
        choices=search_constants.HS_GRAD_YEAR_CHOICES)
    high_school_gpa = forms.FloatField(required=False)
    birthdate = forms.DateField(
        input_formats=['%m/%d/%Y'],
        error_messages={'invalid': 'Enter a valid date: mm/dd/yyyy'})
    gender = forms.ChoiceField(choices=search_constants.GENDER)
    military_status = forms.BooleanField(
        label='Are you affiliated with the military?', required=False)
    learning_location_preference = forms.ChoiceField(
        choices=search_constants.LEARNING_LOCATION_PREFERENCE)
    citizenship = forms.BooleanField(
        label='Are you a US Citizen?', required=False)
    start_date = forms.ChoiceField(
        choices=search_constants.START_DATE)
    how_likely_to_enroll = forms.ChoiceField(
        choices=search_constants.HOW_LIKELY_TO_ENROLL)
    xxTrustedFormToken = forms.CharField(max_length=255, required=False)
    xxTrustedFormCertUrl = forms.CharField(max_length=255, required=False)
    optin_leadid = forms.CharField(max_length=255, required=False)
    area_of_interest = forms.ChoiceField(
        choices=search_constants.AREAS_OF_INTEREST)
    signup_url = forms.URLField(required=False)

    def clean_birthdate(self):
        birthdate = self.cleaned_data.get('birthdate')
        if birthdate:
            return birthdate.strftime('%Y/%m/%d')

    # def clean_postal_code(self):
    #     # todo check ancestors to make sure city and state are valid
    #     return self.cleaned_data['postal_code'].code

    # def clean_city(self):
    #     return self.cleaned_data['city'].code

    # def clean_state(self):
    #     return self.cleaned_data['state'].code

    def custom_clean(self):
        # Cleaning to remove full instances of model objs before saving into JSON field
        # cannot save entire `Campaign` instance, only want the campaign.code
        save_data = copy.deepcopy(self.cleaned_data)
        save_data['campaign'] = save_data['campaign'].code
        save_data['vertical'] = save_data['vertical'].name
        try:
            save_data.pop('exclude_sister_brands_by_offer_id')
        except KeyError:
            pass
        return save_data


class CompleteOfferContentForm(forms.Form):
    offer_id = forms.CharField(max_length=255, required=True)
