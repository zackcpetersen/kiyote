from rest_framework import serializers

from deliveries.models import Delivery, BuyerDelivery, IntegrationDelivery


class DeliveryRelatedSerializer(serializers.Serializer):
    def to_representation(self, delivery):
        if isinstance(delivery.get_type_delivery(), BuyerDelivery):
            serializer = BuyerDeliverySerializer(delivery.get_type_delivery())
        elif isinstance(delivery.get_type_delivery(), IntegrationDelivery):
            serializer = IntegrationDeliverySerializer(delivery.get_type_delivery())
        else:
            raise serializers.ValidationError('Unexpected subclass type of Delivery object')
        return serializer.data


class BaseDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = Delivery
        fields = '__all__'


class BuyerDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerDelivery
        fields = '__all__'


class IntegrationDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = IntegrationDelivery
        fields = '__all__'
