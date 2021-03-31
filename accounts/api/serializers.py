from rest_framework import serializers

from accounts import exceptions as account_exceptions
from accounts.models import User


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(required=False)

    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'id', 'password']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('password'):
            raise account_exceptions.ChangePasswordException()
        return super(UserSerializer, self).update(instance, validated_data)
