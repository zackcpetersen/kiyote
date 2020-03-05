from django.forms import Form, ModelChoiceField

from partners.models import Campaign


class SearchForm(Form):
    campaign = ModelChoiceField(queryset=Campaign.objects.all(),
                                to_field_name='code')
