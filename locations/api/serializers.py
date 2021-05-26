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
        return locations.get('invalid_locations')


class ValidInvalidInheritedLocationsSerializer(
        ValidInvalidLocationsSerializer):
    inherited_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_inherited_locations(locations):
        return LocationSerializer(locations.get('inherited_locations'),
                                  many=True).data


class ValidInvalidWrongContractLocationsSerializer(
        ValidInvalidLocationsSerializer):
    wrong_contract_locations = serializers.SerializerMethodField()

    @staticmethod
    def get_wrong_contract_locations(locations):
        return LocationSerializer(locations.get('wrong_contract_locations'),
                                  many=True).data
