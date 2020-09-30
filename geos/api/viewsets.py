import csv
from django.http import HttpResponse
from rest_framework import views
from rest_framework.authentication import BasicAuthentication, \
    SessionAuthentication
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from geos.exceptions import GeoLocationNotExistsException,\
    GeoAddLocationByCityNotAllowedException, GeoLocationNotFoundException
from geos.forms import GeoAddLocationForm, GeoRemoveLocationForm, \
    GeoDownloadLocationsForm, GeoSearchLocationsForm
from locations import constants
from locations.models import Location
from geos.views import GeoCsvHandler


class GeoAddLocationView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]
    parser_classes = [FormParser, MultiPartParser]

    def post(self, request):
        form = GeoAddLocationForm(request.data)
        if form.is_valid():
            geo = form.cleaned_data.get('geo')
            geo_locations = None
            locations_list = list()
            if form.cleaned_data.get('locations'):
                locations_list = [loc for loc in
                                  form.cleaned_data.get('locations').split(
                                      ',')]
                cities = Location.objects.filter(code__in=locations_list,
                                                 scope=constants.SCOPE_CITY)
                if cities:
                    raise GeoAddLocationByCityNotAllowedException(
                        locations_list)
                geo_locations = Location.objects.filter(
                    code__in=locations_list).exclude(
                    scope=constants.SCOPE_CITY).get_descendants(
                    include_self=True).distinct()
            elif form.data.get('csv_file'):
                geo_csv_handler = GeoCsvHandler(form.data.get('csv_file'))
                locations_list = geo_csv_handler.locations_list
                geo_locations = Location.objects.filter(
                    code__in=locations_list).get_descendants(
                    include_self=True).distinct()
                # exclude city scope locs to resolve duplicate city issue
                geo_locations = geo_locations.exclude(
                    scope=constants.SCOPE_CITY)

            if geo_locations:
                if form.cleaned_data.get('nuke_replace'):
                    geo.locations.clear()
                geo.locations.add(*geo_locations)
                geo.save()
                if form.cleaned_data.get('nuke_replace'):
                    return Response(status=200,
                                    data='All locations removed for {}. '
                                         'Locations {} added to {}'.format(
                                          geo, geo_locations, geo))
                else:
                    return Response(status=200,
                                    data='Locations {} added to {}'.format(
                                        geo_locations, geo))
            else:
                raise GeoLocationNotExistsException(locations_list)
        else:
            return Response(status=400, data=form.errors)


class GeoRemoveLocationView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]
    parser_classes = [FormParser, MultiPartParser]

    def post(self, request):
        form = GeoRemoveLocationForm(request.data)
        if form.is_valid():
            geo = form.cleaned_data.get('geo')
            geo_locations = None
            locations_list = list()
            if form.cleaned_data.get('locations'):
                locations_list = [loc for loc in
                                  form.cleaned_data.get('locations').split(
                                      ',')]
                geo_locations = Location.objects.filter(
                    code__in=locations_list).get_descendants(
                    include_self=True).distinct()

            if geo_locations:
                geo.locations.remove(*geo_locations)
                geo.save()
                return Response(status=200,
                                data='Locations {} removed from {}'.format(
                                    geo_locations, geo))
            else:
                raise GeoLocationNotExistsException(locations_list)
        else:
            return Response(status=400, data=form.errors)


class GeoDownloadLocationsView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]

    def get(self, request):
        form = GeoDownloadLocationsForm(request.GET)
        if form.is_valid():
            geo = form.cleaned_data.get('geo')
            locations = geo.locations.all()
            headers = constants.DOWNLOAD_CSV_HEADERS
            csv_file = self.export_to_csv(geo, locations, headers)
            return csv_file
        else:
            return Response(status=400, data=form.errors)

    def export_to_csv(self, geo, locations, headers):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename={}_locations.csv'.format(geo.buyer_contract)
        writer = csv.writer(response, delimiter=';')
        writer.writerow(headers)
        for loc in locations:
            if loc.scope == constants.SCOPE_POSTAL_CODE:
                writer.writerow(self.csv_row_format(loc))
        return response

    @staticmethod
    def csv_row_format(location):
        return [location.parent.parent.parent.code.upper(),
                location.parent.parent.parent.name,
                location.parent.parent.name,
                location.parent.name,
                location.name,
                'US-{}'.format(location.parent.parent.code.upper())]


class GeoSearchLocationsView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]

    def get(self, request):
        form = GeoSearchLocationsForm(request.GET)
        if form.is_valid():
            geo = form.cleaned_data.get('geo')
            locations_list = [loc for loc in
                              form.cleaned_data.get('locations').split(',')]
            search_locations = geo.locations.filter(
                    code__in=locations_list).get_descendants(
                    include_self=True).distinct()

            if search_locations:
                found = []
                for location in search_locations:
                    found.append(location.code)
                not_found = [code for code in locations_list if code not in found]
                return Response(status=200,
                                data={'found': found, 'not_found': not_found})
            else:
                raise GeoLocationNotFoundException(locations_list, geo)
        else:
            return Response(status=400, data=form.errors)
