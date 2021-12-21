from rest_framework import serializers, validators

# from deliveries.models import BaseDelivery, BuyerDelivery, IntegrationDelivery


class DeliveryRelatedSerializer(serializers.Serializer):
    def to_representation(self, delivery):
        pass
        # if isinstance(delivery.get_type_delivery(), BuyerDelivery):
        #     serializer = BuyerDeliverySerializer(delivery.get_type_delivery())
        # elif isinstance(delivery.get_type_delivery(), IntegrationDelivery):
        #     serializer = IntegrationDeliverySerializer(delivery.get_type_delivery())
        # else:
        #     raise serializers.ValidationError('Unexpected subclass type of Delivery object')
        # return serializer.data


class BaseDeliverySerializer(serializers.ModelSerializer):
    pass
    # class Meta:
    #     model = Delivery
    #     fields = '__all__'


class BuyerDeliverySerializer(serializers.ModelSerializer):
    pass
    # class Meta:
    #     model = BuyerDelivery
    #     fields = '__all__'
    #     validators = [
    #         validators.UniqueTogetherValidator(queryset=BuyerDelivery.objects.all(),
    #                                            fields=['target', 'type'])
    #     ]


class IntegrationDeliverySerializer(serializers.ModelSerializer):
    pass
    # class Meta:
    #     model = IntegrationDelivery
    #     fields = '__all__'
    #     validators = [
    #         validators.UniqueTogetherValidator(queryset=IntegrationDelivery.objects.all(),
    #                                            fields=['target', 'type'])
    #     ]
