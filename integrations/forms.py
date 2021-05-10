from django import forms

from integrations import models as api_models


class ApiSearchForm(forms.Form):
    contract = forms.ModelChoiceField(queryset=api_models.ApiIntegrationContract.objects.all())
    # first_name = forms.CharField(max_length=255)
    # last_name = forms.CharField(max_length=255)
