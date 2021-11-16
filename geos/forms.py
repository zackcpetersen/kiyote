from django import forms

import re

from geos import exceptions as geo_exceptions
from geos.models import Geo
from geos.views import GeoCsvHandler
from locations import constants as location_constants
from locations.models import Location


class GeoForm(forms.Form):
    def clean_locations(self, csv_locations=None):
        locations = csv_locations or self.cleaned_data.get('locations')
        self.cleaned_data['invalid_locations'] = []
        if locations:
            all_locations = re.split(',|\n', locations)
            invalid_scopes = Location.objects.filter(
                code__in=all_locations, scope__in=[
                    location_constants.SCOPE_PLANET,
                    location_constants.SCOPE_COUNTRY,
                    location_constants.SCOPE_CITY
                ]).values_list('code', flat=True).order_by('code')
            if invalid_scopes.exists():
                raise geo_exceptions.GeoAddLocationByInvalidScopeException(
                    invalid_scopes)

            valid_locations = Location.objects.filter(code__in=all_locations)
            invalid_location_codes = list(set(all_locations) - set(
                valid_locations.values_list('code', flat=True)))
            self.cleaned_data['invalid_locations'] = invalid_location_codes

            if valid_locations:
                return valid_locations

    def clean_csv_file(self):
        if self.data.get('csv_file'):
            geo_csv_handler = GeoCsvHandler(self.data.get('csv_file'))
            # Converting to comma-separated string to pass into clean_locations
            locations = ",".join(geo_csv_handler.locations_list)
            return self.clean_locations(csv_locations=locations)


class GeoAddLocationForm(GeoForm):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(),
                                 required=True)
    locations = forms.CharField(label='Locations', max_length=None,
                                required=False)
    csv_file = forms.FileField(max_length=None, required=False)
    nuke_replace = forms.BooleanField(required=False)
    inherit_geos = forms.BooleanField(required=False)

    def clean(self):
        locations = self.cleaned_data.get('locations')
        csv_file = self.data.get('csv_file')
        if locations and csv_file:
            msg = forms.ValidationError(
                'Must pass only one of following: {}'.format(
                    ['locations', 'csv_file']))
            self.add_error('locations', msg)
            self.add_error('csv_file', msg)
        elif not locations and not csv_file and not self.data.get('locations') and not self.data.get('csv_file'):
            msg = forms.ValidationError(
                'Must pass one of following: {}'.format(
                    ['locations', 'csv_file']))
            self.add_error('locations', msg)
            self.add_error('csv_file', msg)
        else:
            return self.cleaned_data


class GeoRemoveLocationForm(GeoForm):
    geos = forms.ModelMultipleChoiceField(queryset=Geo.objects.all(),
                                          required=True)
    locations = forms.CharField(label='Locations', max_length=None,
                                required=False)


class GeoDownloadLocationsForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True)


class GeoSearchLocationsForm(GeoForm):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True)
    locations = forms.CharField(max_length=None, required=False)


class GeoGetInheritedLocationContractsForm(forms.Form):
    geo = forms.ModelChoiceField(queryset=Geo.objects.all(), required=True)
