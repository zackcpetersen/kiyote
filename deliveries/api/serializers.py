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
        validators = [
            validators.UniqueTogetherValidator(queryset=BaseDelivery.objects.all(),
                                               fields=['target', 'type'])
        ]


class BuyerDeliverySerializer(serializers.ModelSerializer):
    base_delivery_data = serializers.SerializerMethodField()

    class Meta:
        model = BuyerDelivery
        fields = '__all__'

    def get_base_delivery_data(self, data):
        return BaseDeliverySerializer(data.base_delivery).data



class IntegrationDeliverySerializer(serializers.ModelSerializer):
    base_delivery_data = serializers.SerializerMethodField()

    class Meta:
        model = IntegrationDelivery
        fields = '__all__'

    def get_base_delivery_data(self, data):
        return BaseDeliverySerializer(data.base_delivery).data
