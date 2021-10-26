from django import forms

from billing.models import BillingIntegrationError, XeroClientCredentials


class XeroAuthenticationForm(forms.Form):
    code = forms.CharField(max_length=255)
    state = forms.CharField(max_length=255)
    scope = forms.CharField(max_length=255)
    errors = forms.CharField(max_length=255, required=False)

    def clean(self):
        state = self.cleaned_data['state']
        integration = XeroClientCredentials.objects.filter(state=state).first()
        if not integration:
            return self.add_error('state', 'No matching integration for {}'.format(state))
        if self.cleaned_data.get('errors'):
            BillingIntegrationError.objects.create(integration=integration,
                                                   error={'request_error': self.errors})
            return self.add_error('errors', self.cleaned_data.get('errors'))

        self.cleaned_data['integration'] = integration
