from rest_framework import serializers

from geos.models import Geo
from locations.api.serializers import LocationSerializer


class GeoSerializer(serializers.ModelSerializer):
    locations = LocationSerializer(many=True, read_only=True)

    class Meta:
        model = Geo
        fields = '__all__'
