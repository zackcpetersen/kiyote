from rest_framework import views
from rest_framework.response import Response

from billing.api import serializers
from billing import controllers
from billing import forms as billing_forms


class PartnerClientBillingView(views.APIView):
    def get(self, request):
        form = billing_forms.BillingDateForm(request.data)
        if form.is_valid():
            controller = controllers.PartnerClientBillingController(**form.cleaned_data)
            controller.generate_queryset()
            # serializer = serializers.BillingClientSerializer(controller)
            return Response(status=200, data={})
        return Response(status=400, data=form.errors)
