from django.forms import Form, ModelChoiceField

from locations.models import Location
from partners.models import Campaign


class SearchForm(Form):
    campaign = ModelChoiceField(queryset=Campaign.objects.all(),
                                to_field_name='code')
    postal_code = ModelChoiceField(queryset=Location.objects.all(),
                                   to_field_name='code')
