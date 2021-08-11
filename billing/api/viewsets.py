from rest_framework import views
from rest_framework.response import Response

from analytics.api import serializers as analytics_serializers
from billing import controllers
from billing import forms as billing_forms


class BillingBaseAPIView(views.APIView):
    def get_billing_data(self, form_data, controller, serializer, user):
        export_invoice = form_data.pop('export_invoice')
        billing_data = controller(**form_data, user=user)
        billing_data.generate_queryset()
        serializer = serializer(billing_data)
        if export_invoice:
            return billing_data.create_csv(billing_data.invoice_queryset)
        return Response(status=200, data=serializer.data)

    def get(self, request, form, controller, serializer):
        form = form(request.GET)
        if form.is_valid():
            return self.get_billing_data(form.cleaned_data, controller, serializer, request.user)
        return Response(status=400, data=form.errors)


class PartnerClientBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.BillingDateForm
        controller = controllers.BillingPartnerClientController
        serializer = analytics_serializers.ClientSerializer
        return super(PartnerClientBillingView, self).get(request, form, controller, serializer)


class BuyerClientBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.BillingDateForm
        controller = controllers.BillingBuyerClientController
        serializer = analytics_serializers.ClientSerializer
        return super(BuyerClientBillingView, self).get(request, form, controller, serializer)


class PartnerContractBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.ClientBillingForm
        controller = controllers.BillingPartnerContractController
        serializer = analytics_serializers.ContractSerializer
        return super(PartnerContractBillingView, self).get(request, form, controller, serializer)


class PartnerContractInvoiceView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.MultiPartnerContractBillingForm
        controller = controllers.BillingPartnerContractExportController
        serializer = analytics_serializers.ContractSerializer
        return super(PartnerContractInvoiceView, self).get(request, form, controller, serializer)


class BuyerContractBillView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.MultiBuyerContractBillingForm
        controller = controllers.BillingBuyerContractExportController
        serializer = analytics_serializers.ContractSerializer
        return super(BuyerContractBillView, self).get(request, form, controller, serializer)


class BuyerContractBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.ClientBillingForm
        controller = controllers.BillingBuyerContractController
        serializer = analytics_serializers.ContractSerializer
        return super(BuyerContractBillingView, self).get(request, form, controller, serializer)


class CampaignBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.PartnerContractBillingForm
        controller = controllers.BillingCampaignController
        serializer = analytics_serializers.CampaignSerializer
        return super(CampaignBillingView, self).get(request, form, controller, serializer)


class OfferContractBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.BuyerContractBillingForm
        controller = controllers.BillingOfferContractController
        serializer = analytics_serializers.OfferContractSerializer
        return super(OfferContractBillingView, self).get(request, form, controller, serializer)
