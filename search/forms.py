from django import forms

from buyers.models import Offer
from contracts import constants as contract_constants
from contracts.models import Vertical
from forms.models import BaseField
from neutron import constants as neutron_constants
from locations.models import Location
from partners.models import Campaign
from products import constants as products_constants
from products.models.education_models import AreaOfInterest, \
    EducationDegreeLevel


class SearchForm(forms.Form):
    campaign = forms.ModelChoiceField(queryset=Campaign.objects.all(),
                                      to_field_name='code')
    # postal_code = forms.ModelChoiceField(queryset=Location.objects.all(),
    #                                      to_field_name='code')
    vertical = forms.ModelChoiceField(queryset=Vertical.objects.all(), to_field_name='name')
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

    def clean(self):
        if self.cleaned_data.get('vertical'):
            self.cleaned_data['vertical_form'] = self.get_vertical_search_form()

    def get_vertical_search_form(self):
        form_name = products_constants.VERTICAL_SEARCH_FORMS.get(self.cleaned_data['vertical'])
        form = eval(form_name)(data=self.data)
        return form


class SearchEducationForm(SearchForm):
    area_of_interest = forms.ModelChoiceField(
        queryset=AreaOfInterest.objects.all(),
        required=False)

    degree_level = forms.ModelChoiceField(
        queryset=EducationDegreeLevel.objects.all(),
        required=False)
