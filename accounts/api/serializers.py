from rest_framework import serializers

from accounts import exceptions as account_exceptions
from accounts.models import User


class UserSerializer(serializers.ModelSerializer):
    pass_valid = serializers.BooleanField(read_only=True)
    password = serializers.CharField(required=False, write_only=True)
    is_admin = serializers.BooleanField(default=False)

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'is_admin', 'client', 'pass_valid', 'password']

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('password'):
            raise account_exceptions.ChangePasswordException()
        return super(UserSerializer, self).update(instance, validated_data)
