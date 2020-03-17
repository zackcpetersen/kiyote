from rest_framework import viewsets

from accounts.api.serializers import UserSerializer
from accounts.models import User


class UserViewSet(viewsets.ModelViewSet):
    """
    API Endpoint to create and view new users
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer

