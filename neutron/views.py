from rest_framework import views
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.permissions import IsAdmin


class HealthCheckView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(status=200, data={'Health Check': 'Active'})


class ConstantsApiView(views.APIView):
    permission_classes = [IsAdmin]

    @staticmethod
    def format_constants(constant):
        data = {val: key for key, val in constant}
        return Response(status=200, data=data)
