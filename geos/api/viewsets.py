from rest_framework import viewsets, views
from rest_framework.authentication import BasicAuthentication, \
    SessionAuthentication
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from geos.exceptions import GeoLocationNotExists
from geos.forms import GeoAddLocationForm, GeoRemoveLocationForm
from geos.models import Geo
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
                    code__in=locations_list).distinct()
            elif request.data.get('csv_file'):
                location_handler = LocationHandler(request.data.get(
                    'csv_file'), add_locs_to_geo=True)
                locations_list = location_handler.locations_list
                geo_locations = Location.objects.filter(
                    code__in=locations_list)

            if geo_locations:
                if request.data.get('nuke_replace'):
                    geo.locations.clear()
                geo.locations.add(*geo_locations)
                geo.save()
                return Response(status=200,
                                data='Locations {} added to {}'.format(
                                    geo_locations, geo))
            else:
                raise GeoLocationNotExists(locations_list)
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
                    code__in=locations_list).distinct()

            if geo_locations:
                geo.locations.remove(*geo_locations)
                geo.save()
                return Response(status=200,
                                data='Locations {} removed from {}'.format(
                                    geo_locations, geo))
            else:
                raise GeoLocationNotExists(locations_list)
