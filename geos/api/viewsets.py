from rest_framework import viewsets, views
from rest_framework.authentication import BasicAuthentication, \
    SessionAuthentication
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from geos.forms import GeoAddLocationForm
from geos.models import Geo
from locations.models import Location


class GeoAddLocationView(views.APIView):
    authentication_classes = [SessionAuthentication, BasicAuthentication]
    parser_classes = [FormParser, MultiPartParser]

    def post(self, request):
        form = GeoAddLocationForm(request.data)
        if form.is_valid():
            geo = Geo.objects.get(pk=request.data.get('geo'))
            locations_list = [loc for loc in
                              request.data.get('locations').split(',')]
            locations = Location.objects.filter(
                code__in=locations_list).distinct()
            if request.data.get('csv_file'):
                pass
            for location in locations:
                if location not in geo.locations.all():
                    geo.locations.add(*locations)
            geo.save()
            return Response(status=200)
        else:
            print('Invalid')
            return Response(status=400)
