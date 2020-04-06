from rest_framework import viewsets, views
from rest_framework.authentication import BasicAuthentication, \
    SessionAuthentication
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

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
            if request.data.get('locations') and request.data.get('csv_file'):
                print('Please only use one field')
                return Response(status=400)
            elif request.data.get('locations'):
                locations_list = [loc for loc in
                                  request.data.get('locations').split(',')]
                geo_locations = Location.objects.filter(
                    code__in=locations_list).distinct()
            elif request.data.get('csv_file'):
                location_handler = LocationHandler(request.data.get(
                    'csv_file'), add_locs_to_geo=True)
                geo_locations = Location.objects.filter(
                    code__in=location_handler.locations_list)
            else:
                print('Locations list or Csv_File required')
                return Response(status=400)

            if request.data.get('nuke_replace'):
                geo.locations.clear()

            if geo_locations:
                geo.locations.add(*geo_locations)
                geo.save()
                return Response(status=200)
            else:
                print('Locations not found.')
                return Response(status=400)
        else:
            print('Invalid Form')
            return Response(status=400)


class GeoRemoveLocationView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]
    parser_classes = [FormParser, MultiPartParser]

    def post(self, request):
        form = GeoRemoveLocationForm(request.data)
        if form.is_valid():
            geo = Geo.objects.get(pk=request.data.get('geo'))
            if request.data.get('locations'):
                locations_list = [loc for loc in
                                  request.data.get('locations').split(',')]
                geo_locations = Location.objects.filter(
                    code__in=locations_list).distinct()
            else:
                print('Locations list required')
                return Response(status=400)

            if geo_locations:
                geo.locations.remove(*geo_locations)
                geo.save()
                return Response(status=200)
            else:
                print('Locations not found in Geo')
                return Response(status=400)
        else:
            print('Invalid Form')
            return Response(status=400)
