from rest_framework import serializers

from deliveries.models import BuyerDelivery


class BuyerDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerDelivery
        fields = '__all__'
