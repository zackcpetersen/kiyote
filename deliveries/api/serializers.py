from rest_framework import serializers, validators

from deliveries.models import BaseDelivery, BuyerDelivery, IntegrationDelivery


class BaseDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = BaseDelivery
        fields = '__all__'
        validators = [
            validators.UniqueTogetherValidator(queryset=BaseDelivery.objects.all(),
                                               fields=['target', 'type'])
        ]


class DeliveryBaseSerializer(serializers.ModelSerializer):
    type = serializers.SerializerMethodField()

    def get_type(self, delivery):
        return delivery.__class__.__name__

    def get_base_delivery_data(self, delivery):
        return BaseDeliverySerializer(delivery.base_delivery).data


class BuyerDeliverySerializer(DeliveryBaseSerializer):
    base_delivery_data = serializers.SerializerMethodField()

    class Meta:
        model = BuyerDelivery
        fields = '__all__'


class IntegrationDeliverySerializer(DeliveryBaseSerializer):
    base_delivery_data = serializers.SerializerMethodField()

    class Meta:
        model = IntegrationDelivery
        fields = '__all__'
