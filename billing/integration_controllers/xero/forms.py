from django import forms

from billing.models import BillingIntegrationError, XeroClientCredentials


class XeroAuthenticationForm(forms.Form):
    code = forms.CharField(max_length=255)
    state = forms.CharField(max_length=255)
    scope = forms.CharField(max_length=255)
    errors = forms.CharField(max_length=255, required=False)

    def clean_state(self):
        integration = XeroClientCredentials.objects.filter(state=self.cleaned_data['state']).first()
        if not integration:
            self.add_error('state', 'No matching integration for {}'.format(self.cleaned_data['state']))
        else:
            self.cleaned_data['integration'] = integration
        return self.cleaned_data['state']

    def clean(self):
        if self.cleaned_data.get('errors'):
            BillingIntegrationError.objects.create(integration=self.cleaned_data['integration'],
                                                   error={'form_errors': self.errors,
                                                          'xero_errors': self.cleaned_data['errors']})
            return self.add_error('errors', self.cleaned_data.get('errors'))
