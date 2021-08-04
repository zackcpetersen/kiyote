from rest_framework import views
from rest_framework.response import Response

from billing.api import serializers
from billing import controllers
from billing import forms as billing_forms


class BillingBaseAPIView(views.APIView):
    def run_billing(self, form_data, controller, serializer):
        billing_data = controller(**form_data)
        billing_data.generate_queryset()
        serializer = serializer(billing_data)
        if form_data.get('export_invoice'):
            return billing_data.export_invoice()
        return Response(status=200, data=serializer.data)

    def get(self, request, form, controller, serializer):
        form = form(request.GET)
        if form.is_valid():
            return self.run_billing(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class PartnerClientBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.BillingDateForm
        controller = controllers.PartnerClientBillingController
        serializer = serializers.ClientsBillingSerializer
        return super(PartnerClientBillingView, self).get(request, form, controller, serializer)


class BuyerClientBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.BillingDateForm
        controller = controllers.BuyerClientBillingController
        serializer = serializers.ClientsBillingSerializer
        return super(BuyerClientBillingView, self).get(request, form, controller, serializer)


class PartnerContractBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.ClientBillingForm
        controller = controllers.PartnerContractBillingController
        serializer = serializers.ContractsBillingSerializer
        return super(PartnerContractBillingView, self).get(request, form, controller, serializer)


class BuyerContractBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.ClientBillingForm
        controller = controllers.BuyerContractBillingController
        serializer = serializers.ContractsBillingSerializer
        return super(BuyerContractBillingView, self).get(request, form, controller, serializer)
