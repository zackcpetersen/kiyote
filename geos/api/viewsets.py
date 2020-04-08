import csv

from django.http import HttpResponse

from rest_framework import viewsets, views
from rest_framework.authentication import BasicAuthentication, \
    SessionAuthentication
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from geos.exceptions import GeoLocationNotExists,\
    GeoAddLocationByCityNotAllowed
from geos.forms import GeoAddLocationForm, GeoRemoveLocationForm
from geos.models import Geo
from locations import constants
from locations.models import Location
from locations.views import LocationHandler


class GeoAddLocationView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]
    parser_classes = [FormParser, MultiPartParser]

    def post(self, request):
        form = GeoAddLocationForm(request.data)
        if form.is_valid():
            geo = Geo.objects.get(pk=request.data.get('geo'))
            geo_locations = None
            locations_list = list()
            if request.data.get('locations'):
                locations_list = [loc for loc in
                                  request.data.get('locations').split(',')]
                geo_locations = Location.objects.filter(
                    code__in=locations_list).exclude(
                    scope=constants.SCOPE_CITY).get_descendants(
                    include_self=True).distinct()
            elif request.data.get('csv_file'):
                location_handler = LocationHandler(request.data.get(
                    'csv_file'), add_locs_to_geo=True)
                locations_list = location_handler.locations_list
                geo_locations = Location.objects.filter(
                    code__in=locations_list).get_descendants(
                    include_self=True).distinct()

            if geo_locations:
                if request.data.get('nuke_replace'):
                    geo.locations.clear()
                geo.locations.add(*geo_locations)
                geo.save()
                if request.data.get('nuke_replace'):
                    return Response(status=200,
                                    data='All locations removed for {}. '
                                         'Locations {} added to {}'.format(
                                          geo, geo_locations, geo))
                else:
                    return Response(status=200,
                                    data='Locations {} added to {}'.format(
                                        geo_locations, geo))
            else:
                raise GeoAddLocationByCityNotAllowed(locations_list)
                # raise GeoLocationNotExists(locations_list)
        else:
            return Response(status=400, data=form.errors)


class GeoRemoveLocationView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]
    parser_classes = [FormParser, MultiPartParser]

    def post(self, request):
        form = GeoRemoveLocationForm(request.data)
        if form.is_valid():
            geo = Geo.objects.get(pk=request.data.get('geo'))
            geo_locations = None
            locations_list = list()
            if request.data.get('locations'):
                locations_list = [loc for loc in
                                  request.data.get('locations').split(',')]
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
                raise GeoLocationNotExists(locations_list)


class GeoDownloadLocationsView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]

    def get(self, request):
        self.geo = Geo.objects.get(pk=request.GET.get('geo'))
        locations = self.geo.locations.all()
        headers = ['iso', 'country', 'region1', 'locality', 'postcode', 'iso2']
        csv_file = self.export_to_csv(locations, headers)
        return csv_file

    def export_to_csv(self, locations, headers):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename={}_locations.csv'.format(self.geo.buyer_contract)
        writer = csv.writer(response, delimiter=';')
        writer.writerow(headers)
        for loc in locations:
            if loc.scope == constants.SCOPE_POSTAL_CODE:
                writer.writerow(self.csv_row_format(loc))
            else:
                descendant_locations = loc.get_descendants(include_self=False)
                for desc_loc in descendant_locations:
                    if desc_loc.scope == constants.SCOPE_CITY:
                        for postal_code in desc_loc.children.all():
                            writer.writerow(self.csv_row_format(postal_code))
                    elif desc_loc.scope == constants.SCOPE_REGION:
                        for city in desc_loc.children.all():
                            for postal_code in city.children.all():
                                writer.writerow(self.csv_row_format(
                                    postal_code))
        return response

    @staticmethod
    def csv_row_format(location):
        return [location.parent.parent.parent.code.upper(),
                location.parent.parent.parent.name,
                location.parent.parent.name,
                location.parent.name,
                location.name,
                'US-{}'.format(location.parent.parent.code.upper())]
