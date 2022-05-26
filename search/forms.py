import copy
import datetime
import pytz

from django import forms
from django.core.validators import RegexValidator
from mptt.querysets import TreeQuerySet

from buyers.models import BuyerContract, Offer, OfferContract
from contracts import constants as contract_constants
from contracts.models import Vertical
from locations import constants as location_constants
from locations.models import Location
from partners.models import Campaign
from products.constants import education_constants, employment_constants, typeform_constants
from search import constants as search_constants
from search import models as search_models


class SearchForm(forms.Form):
    email = forms.EmailField(max_length=255, label='Email')
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all().select_related('contract', 'contract__client'),
                                      to_field_name='code', label='Campaign')
    vertical = forms.ModelChoiceField(queryset=Vertical.objects.all(), to_field_name='name',
                                      label='Vertical')
    exclude_sister_brands_by_offer_id = forms.ModelMultipleChoiceField(
        queryset=Offer.objects.all(), required=False, label='Exclude Sister Brands by Offer ID')
    ip_address = forms.CharField(max_length=39, label='IP Address')
    postal_code = forms.ModelMultipleChoiceField(queryset=Location.objects.filter(
        scope=location_constants.SCOPE_POSTAL_CODE), to_field_name='code', label='Postal Code')
    parent_search = forms.ModelChoiceField(queryset=search_models.ParentSearch.objects.all(),
                                           required=False)

    def __init__(self, *args, **kwargs):
        # contract is passed into form from search aggregator -
        # gives access to api versions and other relevant data
        if kwargs.get('contract'):
            self.contract = kwargs.pop('contract')
        super(SearchForm, self).__init__(*args, **kwargs)

    def handle_postal(self):
        postal = self.cleaned_data.get('postal_code')
        if isinstance(postal, TreeQuerySet):
            postal = postal.first()
        return postal

    def custom_clean(self):
        # Cleaning to remove full instances of model objs before saving into JSON field
        # cannot save entire `Campaign` instance, only want the campaign.code
        if self.cleaned_data:
            save_data = {**self.data,
                         **self.cleaned_data,
                         'campaign': self.cleaned_data['campaign'].code,
                         'vertical': self.cleaned_data['vertical'].name,
                         'postal_code': self.handle_postal().code}
            try:
                save_data.pop('exclude_sister_brands_by_offer_id')
            except KeyError:
                pass
            return save_data
        raise forms.ValidationError('Form does not have cleaned data')


class SearchEducationForm(SearchForm):
    first_name = forms.CharField(max_length=255, validators=[RegexValidator(
        regex=search_constants.NAME_REGEX,
        message=search_constants.NAME_MESSAGE)])
    last_name = forms.CharField(max_length=255, validators=[RegexValidator(
        regex=search_constants.NAME_REGEX,
        message=search_constants.NAME_MESSAGE)])
    phone = forms.CharField(max_length=12, validators=[RegexValidator(
        regex=search_constants.PHONE_REGEX,
        message=search_constants.PHONE_MESSAGE)])
    address = forms.CharField(min_length=5, max_length=100, validators=[RegexValidator(
        regex=search_constants.ADDRESS_REGEX,
        message=search_constants.ADDRESS_MESSAGE)])
    education_level = forms.ChoiceField(choices=education_constants.EDUCATION_LEVEL)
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
        choices=education_constants.LEARNING_LOCATION_PREFERENCE)
    citizenship = forms.BooleanField(
        label='Are you a US Citizen?', required=False)
    start_date = forms.ChoiceField(
        choices=education_constants.START_DATE)
    how_likely_to_enroll = forms.ChoiceField(
        choices=education_constants.HOW_LIKELY_TO_ENROLL)
    # TODO create toggle (on a contract level?) to make these required -
    #  add clean() methods to check them against partner contract? buyer contract? -
    #  see leadid in SearchForm as well
    xxTrustedFormToken = forms.CharField(max_length=255, required=False)
    xxTrustedFormCertUrl = forms.CharField(max_length=255, required=False)
    optin_leadid = forms.CharField(max_length=255, required=False)
    leadidtoken = forms.CharField(max_length=255)
    area_of_interest = forms.ChoiceField(
        choices=education_constants.AREAS_OF_INTEREST)
    degree_level = forms.ChoiceField(choices=education_constants.DEGREE_LEVEL)
    signup_url = forms.URLField(required=False)
    referrer_url = forms.CharField(max_length=255, required=False)
    city = forms.ModelMultipleChoiceField(queryset=Location.objects.filter(
        scope=location_constants.SCOPE_CITY), to_field_name='code')
    state = forms.CharField(max_length=255)

    def clean(self):
        if not self.errors:
            postal = Location.validate_location(
                self.data['postal_code'], [self.data['city'], self.data['state'].lower()])
            self.cleaned_data['postal_code'] = postal
            self.cleaned_data['city'] = self.data['city']
            self.cleaned_data['state'] = self.data['state']

    def clean_birthdate(self):
        birthdate = self.cleaned_data.get('birthdate')
        if birthdate:
            return birthdate.strftime('%m/%d/%Y')

    def clean_state(self):
        state_lower = self.cleaned_data.get('state').lower()
        state_location = Location.objects.filter(scope=location_constants.SCOPE_REGION, code=state_lower).first()
        if state_location:
            return state_location
        else:
            self.add_error('state', 'Select a valid state.')


class SearchEmploymentForm(SearchForm):
    first_name = forms.CharField(max_length=255, validators=[RegexValidator(
        regex=search_constants.NAME_REGEX,
        message=search_constants.NAME_MESSAGE)])
    last_name = forms.CharField(max_length=255, validators=[RegexValidator(
        regex=search_constants.NAME_REGEX,
        message=search_constants.NAME_MESSAGE)])
    phone = forms.CharField(max_length=12, validators=[RegexValidator(
        regex=search_constants.PHONE_REGEX,
        message=search_constants.PHONE_MESSAGE)])
    work_type = forms.MultipleChoiceField(choices=employment_constants.WORK_TYPE_OPTIONS)

    def clean_postal_code(self):
        return self.handle_postal()


class CompleteOfferContentForm(forms.Form):
    offer_id = forms.ModelChoiceField(queryset=Offer.objects.all().select_related(
        'contract__caps', 'contract__form', 'contract__parent',
        'product__educationproduct', 'product__employmentproduct',
        'product__product_group__brand', 'product__product_group__campus',
        'product__product_group__employmentlocation'))


class BaseOfferWhyForm(forms.Form):
    offer_contracts = forms.ModelMultipleChoiceField(queryset=OfferContract.objects.all(), required=False)

    def clean_offer_contracts(self):
        offer_contracts = self.cleaned_data.get('offer_contracts')
        if offer_contracts:
            buyer_contracts = BuyerContract.objects.filter(
                offer_contracts__in=offer_contracts,
                status=contract_constants.STATUS_ACTIVE)
            active_contracts = [contract.inherited_status for contract in buyer_contracts
                                if contract.inherited_status == contract_constants.STATUS_ACTIVE]

            if not active_contracts:
                self.add_error('offer_contracts', 'Make sure offer contracts are active before testing OfferWhy!')

        return offer_contracts


class EducationOfferWhyForm(SearchEducationForm, BaseOfferWhyForm):
    pass


class EmploymentOfferWhyForm(SearchEmploymentForm, BaseOfferWhyForm):
    pass


class ParentSearchGetForm(forms.Form):
    id = forms.ModelChoiceField(queryset=search_models.ParentSearch.objects.all(), required=False)
    email = forms.EmailField(max_length=240, required=False)
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all().select_related('contract'),
                                      to_field_name='code', label='Campaign', required=False)
    start_date = forms.DateTimeField(required=False)
    end_date = forms.DateTimeField(required=False)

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
