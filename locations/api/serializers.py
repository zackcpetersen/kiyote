from rest_framework import serializers

from locations.models import Location


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['code', 'name']


class InheritedLocationSerializer(serializers.ModelSerializer):
    contract_id = serializers.SerializerMethodField()
    contract_name = serializers.SerializerMethodField()

    class Meta:
        model = Location
        fields = ['code', 'name', 'contract_id', 'contract_name']

    @staticmethod
    def get_contract_id(location):
        if hasattr(location, 'contract_id'):
            return location.contract_id

    @staticmethod
    def get_contract_name(location):
        if hasattr(location, 'contract_name'):
            return location.contract_name


class InheritedLocationContractSerializer(serializers.Serializer):
    contract_id = serializers.SerializerMethodField()
    contract_name = serializers.SerializerMethodField()

    @staticmethod
    def get_contract_id(contract):
        return contract.id

    @staticmethod
    def get_contract_name(contract):
        return contract.name


class ValidInvalidLocationsSerializer(serializers.Serializer):
    valid_locations = serializers.SerializerMethodField()
    invalid_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_valid_locations(locations):
        return LocationSerializer(locations.get('valid_locations'),
                                  many=True).data

    @staticmethod
    def get_invalid_locations(locations):
        return locations.get('invalid_locations')


class ValidInvalidInheritedLocationsSerializer(
        ValidInvalidLocationsSerializer):
    inherited_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_inherited_locations(locations):
        return InheritedLocationSerializer(
            locations.get('inherited_locations'), many=True).data


class ValidInvalidWrongContractLocationsSerializer(
        ValidInvalidLocationsSerializer):
    wrong_contract_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_wrong_contract_locations(locations):
        return LocationSerializer(locations.get('wrong_contract_locations'),
                                  many=True).data


class FoundNotFoundInvalidLocationsSerializer(serializers.Serializer):
    found_locations = serializers.SerializerMethodField()
    not_found_locations = serializers.SerializerMethodField()
    invalid_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_found_locations(locations):
        return InheritedLocationSerializer(
            locations.get('found_locations'), many=True).data

    @staticmethod
    def get_not_found_locations(locations):
        return LocationSerializer(locations.get('not_found_locations'),
                                  many=True).data

    @staticmethod
    def get_invalid_locations(locations):
        return locations.get('invalid_locations')
