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
            locations = None
            geo = Geo.objects.get(pk=request.data.get('geo'))
            if request.data.get('locations'):
                locations_list = [loc for loc in
                                  request.data.get('locations').split(',')]
                locations = Location.objects.filter(
                    code__in=locations_list).distinct()
            elif request.data.get('csv_file'):
                csv_file = request.data['file']
            else:
                print('Locations list or Csv_File required')
                return Response(status=400)

            geo.locations.add(*locations)
            geo.save()
            return Response(status=200)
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
                locations = Location.objects.filter(
                    code__in=locations_list).distinct()
            else:
                print('Locations list required')
                return Response(status=400)

            geo.locations.remove(*locations)
            geo.save()
            return Response(status=200)
        else:
            print('Invalid Form')
            return Response(status=400)
