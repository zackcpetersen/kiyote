from django import forms

from buyers.models import Offer
from contracts import constants as contract_constants
from forms.models import BaseField
from locations.models import Location
from partners.models import Campaign
from products.models.education_models import AreaOfInterest, \
    EducationDegreeLevel


class SearchForm(forms.Form):
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all(),
                                      to_field_name='code')
    postal_code = forms.ModelChoiceField(queryset=Location.objects.all(),
                                         to_field_name='code')
    vertical = forms.ChoiceField(choices=contract_constants.VERTICAL_CHOICES)
    exclude_sister_brands_by_offer_id = forms.ModelMultipleChoiceField(
        queryset=Offer.objects.all(), required=False)

    def __init__(self, *args, **kwargs):
        super(SearchForm, self).__init__(*args, **kwargs)
        self.generate_base_fields(kwargs.get('data'))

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
    area_of_interest = forms.ModelChoiceField(
        queryset=AreaOfInterest.objects.all(), to_field_name='pk',
        required=False)

    degree_level = forms.ModelChoiceField(
        queryset=EducationDegreeLevel.objects.all(),
        to_field_name='pk',
        required=False)


class CompleteOfferContentForm(forms.Form):
    offer_id = forms.CharField(max_length=255, required=True)
