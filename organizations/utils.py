from rest_framework.response import Response


def is_tenant_paused(request):
    if request.tenant.paused:
        return Response(status=503, data={'message': 'This tenant is currently unavailable. Please try again later.'})
