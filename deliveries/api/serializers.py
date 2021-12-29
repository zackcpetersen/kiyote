from rest_framework import serializers, validators

from deliveries.models import BaseDelivery, BuyerDelivery, IntegrationDelivery


class DeliveryRelatedSerializer(serializers.Serializer):
    def to_representation(self, delivery):
        if hasattr(delivery.buyer_contract):
            serializer = BuyerDeliverySerializer(delivery)
        elif hasattr(delivery.integration_contract):
            serializer = IntegrationDeliverySerializer(delivery)
        else:
            raise serializers.ValidationError('Unexpected subclass type of Delivery object')
        return serializer.data


class BaseDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = BaseDelivery
        fields = '__all__'


class BuyerDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = BuyerDelivery
        fields = '__all__'
        validators = [
            validators.UniqueTogetherValidator(queryset=BuyerDelivery.objects.all(),
                                               fields=['target', 'type'])
        ]


class IntegrationDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = IntegrationDelivery
        fields = '__all__'
        validators = [
            validators.UniqueTogetherValidator(queryset=IntegrationDelivery.objects.all(),
                                               fields=['target', 'type'])
        ]
