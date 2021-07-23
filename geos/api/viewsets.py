from rest_framework import views
from rest_framework.authentication import BasicAuthentication, \
    SessionAuthentication
from rest_framework.response import Response

from buyers.models import BuyerContract
from geos.exceptions import GeoContractNotFoundException
from geos.forms import GeoAddLocationForm, GeoRemoveLocationForm, \
    GeoDownloadLocationsForm, GeoSearchLocationsForm, \
    GeoGetInheritedLocationContractsForm
from locations import constants
from locations.api.serializers import InheritedLocationContractSerializer, \
    ValidInvalidInheritedLocationsSerializer, \
    ValidInvalidWrongContractLocationsSerializer, \
    FoundNotFoundInvalidLocationsSerializer
from locations.models import Location
from neutron.csv_controller import GenerateCSVController


class GeoView(views.APIView):
    authentication_classes = [BasicAuthentication, SessionAuthentication]

    @staticmethod
    def get_geo_contract(geo):
        if hasattr(geo, 'buyercontract'):
            geo_contract = geo.buyercontract
        elif hasattr(geo, 'offercontract'):
            geo_contract = geo.offercontract
        elif hasattr(geo, 'apiintegrationcontract'):
            geo_contract = geo.apiintegrationcontract
        else:
            raise GeoContractNotFoundException(geo)

        return geo_contract


class GeoAddLocationView(GeoView):
    def post(self, request):
        form = GeoAddLocationForm(request.data)
        if form.is_valid():
            geos = form.cleaned_data.get('geos')
            valid_locations_to_add, \
                invalid_locations_to_add = form.cleaned_data.get(
                    'locations') if form.cleaned_data.get(
                        'locations') else form.cleaned_data.get('csv_file')
            filtered_locations_to_add = Location.objects.none()
            found_inherited_locations = Location.objects.none()

            for geo in geos:
                geo_contract = self.get_geo_contract(geo)
                if form.cleaned_data.get('nuke_replace'):
                    geo.locations.clear()
                    geo_contract.toggle_geo_inheritance = False
                    geo_contract.save()

                # Grab inherited locations, find if locations_to_add are in
                # inherited locations, filter out found locations
                if form.cleaned_data.get('toggle_geo_inheritance') or geo_contract.toggle_geo_inheritance:
                    geo_contract.toggle_geo_inheritance = True
                    geo_contract.save()
                    inherited_locations, found_inherited_locations,\
                        filtered_locations_to_add = self.find_inherited_locations(
                            geo_contract, valid_locations_to_add,
                            filtered_locations_to_add,
                            found_inherited_locations)
                else:
                    filtered_locations_to_add = valid_locations_to_add

                # if state locations uploaded to add, grab descendant postals
                state_descendant_locations = self.get_state_descendant_locations(
                    filtered_locations_to_add)

                # add both filtered and state descendant locations to geo
                geo_contract.geo.locations.add(*filtered_locations_to_add)
                geo_contract.geo.locations.add(*state_descendant_locations)

            serializer = ValidInvalidInheritedLocationsSerializer({
                'valid_locations': filtered_locations_to_add,
                'invalid_locations': invalid_locations_to_add,
                'inherited_locations': found_inherited_locations})
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def find_inherited_locations(self, geo_contract, locations_to_add,
                                 filtered_locations_to_add,
                                 found_inherited_locations):
        inherited_locations = geo_contract.inherited_locations
        if hasattr(geo_contract, 'offer'):
            inherited_locations |= geo_contract.parent.inherited_locations

        for location in locations_to_add:
            if location in inherited_locations:
                found_inherited_locations |= inherited_locations.filter(
                    pk=location.pk)
            else:
                filtered_locations_to_add |= locations_to_add.filter(
                    pk=location.pk)
        # remove duplicate inherited locations from current contract geo if
        # current contract geo location also exists as inherited location
        inherited_locations, found_inherited_locations = self.remove_duplicate_inherited_locations(
            geo_contract, locations_to_add, inherited_locations,
            found_inherited_locations)

        return inherited_locations, found_inherited_locations,\
            filtered_locations_to_add

    @staticmethod
    def get_state_descendant_locations(filtered_locations_to_add):
        descendant_locations = Location.objects.none()
        state_locations = filtered_locations_to_add.filter(
            scope=constants.SCOPE_REGION)
        for location in state_locations:
            descendant_locations |= location.get_descendants().filter(
                scope=constants.SCOPE_POSTAL_CODE)
        return descendant_locations

    @staticmethod
    def remove_duplicate_inherited_locations(geo_contract, locations_to_add,
                                             inherited_locations,
                                             found_inherited_locations):
        # if toggle_geo_inheritance activated after previous
        # nuke/replace need to remove locations on current geo if
        # found same location in inherited
        for location in inherited_locations:
            if location in geo_contract.geo.locations.all() and hasattr(
                    location, 'contract_id'):
                geo_contract.geo.locations.remove(location)

        inherited_locations = geo_contract.inherited_locations
        if not locations_to_add:
            found_inherited_locations = inherited_locations
        return inherited_locations, found_inherited_locations


class GeoRemoveLocationView(GeoView):
    def post(self, request):
        form = GeoRemoveLocationForm(request.data)
        if form.is_valid():
            geos = form.cleaned_data.get('geos')
            valid_locations_to_remove, \
                invalid_locations_to_remove = form.cleaned_data.get(
                    'locations')
            filtered_locations_to_remove = Location.objects.none()
            wrong_contract_locations = Location.objects.none()

            for geo in geos:
                geo_contract = self.get_geo_contract(geo)

                # filter locations_to_remove to make sure they belong to
                # current contract geo
                filtered_locations_to_remove, \
                    wrong_contract_locations = self.filter_removal_locations(
                        geo_contract, valid_locations_to_remove,
                        filtered_locations_to_remove, wrong_contract_locations)

                # if state locations uploaded to remove, grab
                # descendant postals
                descendant_locations_to_remove = self.get_state_descendant_locations(
                    geo_contract, filtered_locations_to_remove)

                # remove both filtered and state descendant locations to geo
                geo_contract.geo.locations.remove(
                    *filtered_locations_to_remove)
                geo_contract.geo.locations.remove(
                    *descendant_locations_to_remove)

            serializer = ValidInvalidWrongContractLocationsSerializer({
                'valid_locations': filtered_locations_to_remove,
                'invalid_locations': invalid_locations_to_remove,
                'wrong_contract_locations': wrong_contract_locations})
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    @staticmethod
    def get_state_descendant_locations(geo_contract,
                                       filtered_locations_to_remove):
        descendant_locations_to_remove = Location.objects.none()
        state_locations_to_remove = filtered_locations_to_remove.filter(
            scope=constants.SCOPE_REGION)
        for location in state_locations_to_remove:
            if location in geo_contract.geo.locations.all():
                descendant_locations_to_remove |= location.get_descendants().filter(
                    scope=constants.SCOPE_POSTAL_CODE)
        return descendant_locations_to_remove

    @staticmethod
    def filter_removal_locations(geo_contract, locations_to_remove,
                                 filtered_locations_to_remove,
                                 wrong_contract_locations):
        for location in locations_to_remove:
            if location in geo_contract.geo.locations.all():
                filtered_locations_to_remove |= locations_to_remove.filter(
                    pk=location.pk)
            else:
                wrong_contract_locations |= locations_to_remove.filter(
                    pk=location.pk)
        return filtered_locations_to_remove, wrong_contract_locations


class GeoDownloadLocationsView(GeoView):
    def get(self, request):
        form = GeoDownloadLocationsForm(request.GET)
        if form.is_valid():
            geo_contract = self.get_geo_contract(form.cleaned_data.get('geo'))

            if geo_contract.toggle_geo_inheritance:
                row_locations = geo_contract.inherited_locations
            else:
                row_locations = geo_contract.geo.locations

            rows = self.create_geo_csv_rows(geo_contract, row_locations)

            csv_controller = GenerateCSVController(
                headers=[], rows=rows,
                filename='{}_{}_locations'.format(geo_contract.name,
                                                  geo_contract.pk))
            return csv_controller.create_csv()
        return Response(status=400, data=form.errors)

    def create_geo_csv_rows(self, geo_contract, row_locations):
        rows = row_locations.filter(
            scope=constants.SCOPE_POSTAL_CODE).values_list(
            'code').distinct()
        # offercontract inheritance doesn't include self due to both
        # buyercontracts and offercontracts in same mptt tree
        if hasattr(geo_contract, 'offer'):
            rows |= geo_contract.geo.locations.filter(
                scope=constants.SCOPE_POSTAL_CODE).values_list(
                'code').distinct()

        return rows


class GeoSearchLocationsView(GeoView):
    def get(self, request):
        form = GeoSearchLocationsForm(request.GET)
        if form.is_valid():
            geo_contract = self.get_geo_contract(form.cleaned_data.get('geo'))
            valid_search_locations, \
                invalid_search_locations = form.cleaned_data.get('locations')
            found_search_locations = Location.objects.none()
            not_found_search_locations = Location.objects.none()

            # find locations used to search in geos
            found_search_locations, \
                not_found_search_locations = self.find_search_locations(
                    geo_contract, valid_search_locations,
                    found_search_locations, not_found_search_locations)

            serializer = FoundNotFoundInvalidLocationsSerializer({
                'found_locations': found_search_locations,
                'not_found_locations': not_found_search_locations,
                'invalid_locations': invalid_search_locations})
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    @staticmethod
    def find_search_locations(geo_contract, valid_search_locations,
                              found_search_locations,
                              not_found_search_locations):
        if geo_contract.toggle_geo_inheritance:
            search_locations = geo_contract.inherited_locations
            if hasattr(geo_contract, 'offer'):
                search_locations |= geo_contract.parent.inherited_locations
        else:
            search_locations = geo_contract.geo.locations

        for location in valid_search_locations:
            if location in search_locations:
                found_search_locations |= search_locations.filter(
                    pk=location.pk)
            else:
                not_found_search_locations |= valid_search_locations.filter(
                    pk=location.pk)

        return found_search_locations, not_found_search_locations


class GeoGetInheritedLocationContractsView(GeoView):
    def get(self, request):
        form = GeoGetInheritedLocationContractsForm(request.GET)
        if form.is_valid():
            geo = form.cleaned_data.get('geo')
            geo_contract = self.get_geo_contract(geo)
            inherited_location_contracts = BuyerContract.objects.none()
            if geo_contract.toggle_geo_inheritance:
                inherited_location_contracts = self.get_inherited_location_contracts(
                    geo_contract)

            serializer = InheritedLocationContractSerializer(
                inherited_location_contracts, many=True)

            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    @staticmethod
    def get_inherited_location_contracts(geo_contract):
        if hasattr(geo_contract, 'offer'):
            inherited_location_contracts = \
                geo_contract.parent.inherited_location_contracts
        else:
            inherited_location_contracts = \
                geo_contract.inherited_location_contracts
        return inherited_location_contracts
