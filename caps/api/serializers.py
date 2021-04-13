from rest_framework import serializers

from caps.models import Caps, DayCap, MonthCap


class DayCapSerializer(serializers.ModelSerializer):
    class Meta:
        model = DayCap
        fields = '__all__'


class MonthCapSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonthCap
        fields = '__all__'


class CapsSerializer(serializers.ModelSerializer):
    day_caps = DayCapSerializer(many=True, read_only=True)
    month_caps = MonthCapSerializer(many=True, read_only=True)

    class Meta:
        model = Caps
        fields = ['id', 'month_caps', 'day_caps']


class DayCapBulkCreateSerializer(serializers.Serializer):
    parent = serializers.IntegerField()
    limit = serializers.IntegerField(write_only=True)
    dates = serializers.CharField(write_only=True)
    caps = DayCapSerializer(many=True, read_only=True, required=False)


class DayCapBulkDeleteSerializer(serializers.Serializer):
    caps = serializers.CharField()


class CapGenericSerializer(serializers.Serializer):
    date = serializers.DateField()
    limit = serializers.IntegerField()
    sold = serializers.IntegerField()
    is_capped = serializers.BooleanField()
    id = serializers.IntegerField()


class MonthDayCapGenericSerializer(serializers.Serializer):
    parent = serializers.IntegerField()
    month_caps = CapGenericSerializer(many=True)
    day_caps = CapGenericSerializer(many=True)
