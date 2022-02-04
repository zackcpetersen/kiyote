from rest_framework import serializers

from accounts import exceptions as account_exceptions
from accounts.models import User, UserAvatar, UserChangeLog
from clients.api.serializers import BaseClientSerializer
from organizations.models import Organization
from organizations.api.serializers import OrganizationSerializer


class UserAvatarSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserAvatar
        fields = '__all__'


class UserSerializer(serializers.ModelSerializer):
    pass_valid = serializers.BooleanField(read_only=True)
    password = serializers.CharField(required=False, write_only=True)
    is_admin = serializers.BooleanField(default=False)
    user_avatar = UserAvatarSerializer(read_only=True)
    client_data = serializers.SerializerMethodField()
    organization = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'is_admin', 'client',
                  'client_data', 'pass_valid', 'password', 'user_avatar', 'organization']

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('password'):
            raise account_exceptions.ChangePasswordException()
        return super(UserSerializer, self).update(instance, validated_data)

    def get_client_data(self, user):
        return BaseClientSerializer(user.client).data

    def get_organization(self, user):
        return OrganizationSerializer(Organization.objects.first()).data


class UserChangeLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserChangeLog
        fields = '__all__'
