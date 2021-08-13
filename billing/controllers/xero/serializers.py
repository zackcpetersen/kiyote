from rest_framework import serializers


class XeroLoginUrlSerializer(serializers.Serializer):
    authorize = serializers.URLField()
    message = serializers.CharField(max_length=255)


class XeroSuccessfulAutheniticationSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    message = serializers.CharField(max_length=255)
    billing_integration_error_id = serializers.IntegerField(required=False)
