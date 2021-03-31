from rest_framework import serializers

from accounts import exceptions as account_exceptions
from accounts.models import User


class UserSerializer(serializers.ModelSerializer):
    pass_valid = serializers.BooleanField(read_only=True)
    password = serializers.CharField(required=False)

    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'id', 'pass_valid', 'password']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('password'):
            raise account_exceptions.ChangePasswordException()
        return super(UserSerializer, self).update(instance, validated_data)
