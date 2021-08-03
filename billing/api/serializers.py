from rest_framework import serializers


class IdNameTotalsSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    lead_count = serializers.IntegerField()
    sold_count = serializers.IntegerField()
    revenue = serializers.IntegerField()


class ClientSerializer(serializers.Serializer):
    clients = IdNameTotalsSerializer(many=True)
