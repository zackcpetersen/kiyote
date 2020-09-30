from django import forms

from geos.models import Geo


class GeoAddLocationForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True,
                                 widget=forms.HiddenInput())
    locations = forms.CharField(label='Locations', max_length=None,
                                widget=forms.Textarea(), required=False,
                                help_text='Enter multiple postal, state, or '
                                          'country separated by return or '
                                          'comma. States must be entered in '
                                          'abbreviated format.')
    csv_file = forms.FileField(label='Upload CSV File', max_length=None,
                               widget=forms.FileInput(), required=False)
    nuke_replace = forms.BooleanField(required=False)

    def clean(self):
        locations = self.cleaned_data.get('locations')
        csv_file = self.data.get('csv_file')
        if locations and csv_file:
            msg = forms.ValidationError(
                'Must pass only one of following: {}'.format(
                    ['locations', 'csv_file']))
            self.add_error('locations', msg)
            self.add_error('csv_file', msg)
        elif not locations and not csv_file:
            msg = forms.ValidationError(
                'Must pass one of following: {}'.format(
                    ['locations', 'csv_file']))
            self.add_error('locations', msg)
            self.add_error('csv_file', msg)
        else:
            return self.cleaned_data


class GeoRemoveLocationForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True,
                                 widget=forms.HiddenInput())
    locations = forms.CharField(max_length=None, widget=forms.Textarea(),
                                required=False)


class GeoDownloadLocationsForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True,
                                 widget=forms.HiddenInput())


class GeoSearchLocationsForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True,
                                 widget=forms.HiddenInput())
    locations = forms.CharField(max_length=None, widget=forms.Textarea(),
                                required=False)
