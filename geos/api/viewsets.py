import csv
import functools
import operator
from django.http import HttpResponse
from rest_framework import views
from rest_framework.authentication import BasicAuthentication, \
    SessionAuthentication
from rest_framework.response import Response

from geos.forms import GeoAddLocationForm, GeoRemoveLocationForm, \
    GeoDownloadLocationsForm, GeoSearchLocationsForm
from locations import constants
from locations.api.serializers import LocationSerializer


class GeoAddLocationView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]

    def post(self, request):
        form = GeoAddLocationForm(request.data)
        if form.is_valid():
            geos = form.cleaned_data.get('geos')
            geo_locations = form.cleaned_data.get('locations') if form.cleaned_data.get(
                'locations') else form.cleaned_data.get('csv_file')

            for geo in geos:
                if form.cleaned_data.get('nuke_replace'):
                    geo.locations.clear()
                geo.locations.add(*geo_locations)
                locations = geo.locations.all()
                descendant_locations = []
                state_locations = [location for location in locations if location.scope == constants.SCOPE_REGION]
                for location in state_locations:
                    descendant_locations.append([
                        loc for loc in location.get_descendants().filter(
                            scope=constants.SCOPE_POSTAL_CODE)])
                if descendant_locations:
                    geo.locations.add(*functools.reduce(operator.iconcat, descendant_locations, []))
            serializer = LocationSerializer(geo_locations, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class GeoRemoveLocationView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]

    def post(self, request):
        form = GeoRemoveLocationForm(request.data)
        if form.is_valid():
            geos = form.cleaned_data.get('geos')
            geo_locations = form.cleaned_data.get('locations')

            for geo in geos:
                if geo_locations:
                    geo.locations.remove(*geo_locations)
            serializer = LocationSerializer(geo_locations, many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class GeoDownloadLocationsView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]

    def get(self, request):
        form = GeoDownloadLocationsForm(request.GET)
        if form.is_valid():
            geo = form.cleaned_data.get('geo')
            locations = geo.locations.all()
            csv_file = self.export_to_csv(geo, locations)
            return csv_file
        else:
            return Response(status=400, data=form.errors)

    def export_to_csv(self, geo, locations):
        response = HttpResponse(
            content_type='text/csv',
            headers={'Content-Disposition': 'attachment; filename="{}_locations.csv"'.format(geo.buyercontract.pk)})
        writer = csv.writer(response, delimiter=',')
        for location in locations:
            if location.scope == constants.SCOPE_POSTAL_CODE:
                writer.writerow([location.code])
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
                include_self=True).exclude(
                scope=constants.SCOPE_CITY).distinct()

            found = []
            if search_locations:
                for location in search_locations:
                    found.append(location.code)
            not_found = [code for code in locations_list if code not in found]
            return Response(status=200,
                            data={'found': found, 'not_found': not_found})
        else:
            return Response(status=400, data=form.errors)
