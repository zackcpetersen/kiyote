from rest_framework import serializers

from locations.models import Location


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['code', 'name']


class ValidInvalidLocationsSerializer(serializers.Serializer):
    valid_locations = serializers.SerializerMethodField()
    invalid_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_valid_locations(locations):
        return LocationSerializer(locations.get('valid_locations'),
                                  many=True).data

    @staticmethod
    def get_invalid_locations(locations):
        if locations.get('invalid_locations'):
            return 'Locations matching codes {} do not exist in ' \
                   'database'.format(locations.get('invalid_locations'))
        return []


class ValidInvalidInheritedLocationsSerializer(
        ValidInvalidLocationsSerializer):
    inherited_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_inherited_locations(locations):
        if locations.get('inherited_locations'):
            location_codes = [str(location.code) for location in locations.get(
                'inherited_locations')]
            return 'Inherited Locations {} found in parent ' \
                   'contracts.'.format(location_codes)
        return []


class ValidInvalidWrongContractLocationsSerializer(
        ValidInvalidLocationsSerializer):
    wrong_contract_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_wrong_contract_locations(locations):
        if locations.get('wrong_contract_locations'):
            location_codes = [str(location.code) for location in locations.get(
                'wrong_contract_locations')]
            return 'Cannot remove locations {} not found in current ' \
                   'contract'.format(location_codes)
        return []
