from django.forms import Form, ModelChoiceField, ChoiceField
from forms.models import BaseField
from locations.models import Location
from partners.models import Campaign
from products import constants as products_constants
from products.models.education_models import AreaOfInterest


class SearchForm(Form):
    campaign = ModelChoiceField(queryset=Campaign.objects.all(),
                                to_field_name='code')
    postal_code = ModelChoiceField(queryset=Location.objects.all(),
                                   to_field_name='code')
    vertical = ChoiceField(choices=products_constants.VERTICAL_CHOICES)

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
    area_of_interest = ModelChoiceField(queryset=AreaOfInterest.objects.all(),
                                        to_field_name='pk', required=False)
