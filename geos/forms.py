from django import forms

from geos import constants as geo_constants
from geos import exceptions as geo_exceptions
from geos.models import Geo
from geos.views import GeoCsvHandler
from locations import constants as location_constants
from locations.models import Location


class GeoForm(forms.Form):
    def clean_locations(self, csv_locations=None):
        form_locations = csv_locations if csv_locations else self.cleaned_data.get('locations')
        if form_locations:
            locations = [loc.strip() for loc in form_locations.split(',')]
            cities = [loc.code for loc in Location.objects.filter(
                code__in=locations, scope=location_constants.SCOPE_CITY)]
            if cities:
                raise geo_exceptions.GeoAddLocationByCityNotAllowedException(
                    cities)

            # Subtracting two sets to get difference and find invalid locations
            valid_locations = Location.objects.filter(
                code__in=locations).distinct()
            invalid_locations = set(locations) - set(
                valid_locations.values_list('code', flat=True))
            if invalid_locations:
                error_locations = list(invalid_locations).sort()
                raise geo_exceptions.GeoLocationNotExistsException(
                    error_locations)

            return valid_locations

    def clean_csv_file(self):
        if self.data.get('csv_file'):
            geo_csv_handler = GeoCsvHandler(self.data.get('csv_file'))
            # Converting to comma-separated string to pass into clean_locations
            locations = ",".join(geo_csv_handler.locations_list)
            return self.clean_locations(csv_locations=locations)


class GeoAddLocationForm(GeoForm):
    geos = forms.ModelMultipleChoiceField(queryset=Geo.objects.all(),
                                          widget=forms.SelectMultiple(),
                                          required=True)
    locations = forms.CharField(label='Locations', max_length=None,
                                widget=forms.Textarea(), required=False,
                                help_text=geo_constants.LOC_HELP_TEXT)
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


class GeoRemoveLocationForm(GeoForm):
    geos = forms.ModelMultipleChoiceField(queryset=Geo.objects.all(),
                                          widget=forms.SelectMultiple(),
                                          required=True)
    locations = forms.CharField(label='Locations', max_length=None,
                                widget=forms.Textarea(), required=False,
                                help_text=geo_constants.LOC_HELP_TEXT)


class GeoDownloadLocationsForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True,
                                 widget=forms.HiddenInput())


class GeoSearchLocationsForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True,
                                 widget=forms.HiddenInput())
    locations = forms.CharField(max_length=None, widget=forms.Textarea(),
                                required=False)
