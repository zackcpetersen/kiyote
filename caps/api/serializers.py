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
        fields = ['pk', 'day_caps', 'month_caps']


class DayCapGenericSerializer(serializers.Serializer):
    day = serializers.DateField()
    limit = serializers.IntegerField()
    leads = serializers.IntegerField()
    # is_capped = serializers.BooleanField()


class MonthCapGenericSerializer(serializers.Serializer):
    month = serializers.DateField()
    limit = serializers.IntegerField()
    leads = serializers.IntegerField()
    is_capped = serializers.BooleanField()
    day_caps = DayCapGenericSerializer(many=True)
