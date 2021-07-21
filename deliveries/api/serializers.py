from rest_framework import serializers

from deliveries.models import BuyerDelivery, IntegrationDelivery


class BuyerDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerDelivery
        fields = '__all__'


class IntegrationDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = IntegrationDelivery
        fields = '__all__'
