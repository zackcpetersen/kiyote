from rest_framework import views
from rest_framework.response import Response

from analytics.api import serializers as analytics_serializers
from billing.api import serializers as billing_serializers
from billing import controllers
from billing import forms as billing_forms

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from billing.integration_controllers.xero.xero_controller import XeroIntegrationController


class BillingBaseAPIView(views.APIView):
    def get_billing_data(self, form_data, controller, serializer, user):
        export_invoice = form_data.pop('export_invoice') if form_data.get('export_invoice') else False
        billing_data = controller(**form_data, user=user)
        billing_data.generate_queryset()
        serializer = serializer(billing_data)
        if export_invoice:
            return billing_data.create_csv()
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
        serializer = billing_serializers.BillingContractSerializer
        return super(PartnerContractBillingView, self).get(request, form, controller, serializer)


class BuyerContractBillingView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.ClientBillingForm
        controller = controllers.BillingBuyerContractController
        serializer = billing_serializers.BillingContractSerializer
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


class PartnerContractCreateDraftView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.MultiPartnerContractBillingForm
        controller = controllers.BillingPartnerContractDraftController
        serializer = billing_serializers.BillingContractSerializer
        return super(PartnerContractCreateDraftView, self).get(request, form, controller, serializer)


class BuyerContractCreateDraftView(BillingBaseAPIView):
    def get(self, request, **kwargs):
        form = billing_forms.MultiBuyerContractBillingForm
        controller = controllers.BillingBuyerContractDraftController
        serializer = billing_serializers.BillingContractSerializer
        return super(BuyerContractCreateDraftView, self).get(request, form, controller, serializer)


class ExportDraftView(views.APIView):
    def get(self, request):
        form = billing_forms.BillingDraftForm(request.GET)
        if form.is_valid():
            controller = controllers.BillingDraftExportController(form.cleaned_data)
            return controller.create_csv()
        return Response(status=400, data=form.errors)


class BaseInvoiceView(views.APIView):
    def post(self, request, form, **kwargs):
        form = form(request.data)
        if form.is_valid():
            controller = eval(form.cleaned_data['integration'].controller)(form_data=form.cleaned_data)
            if controller.needs_initial_auth:
                return controller.initial_authorization()
            # controller.generate_invoices()
            # integration_form = form.cleaned_data['form'](request.data)
            # if integration_form.is_valid():
            #     # TODO this isn't finished
            #     controller = integration_form.cleaned_data['integration'].controller(
            #         form_data={**form.cleaned_data, **integration_form.cleaned_data})
            #     controller.generate_invoices()
            #
            #     return Response(status=200, data={'successful': True})
            # return Response(status=400, data=integration_form.errors)
        return Response(status=400, data=form.errors)


class SendReceivableView(BaseInvoiceView):
    authentication_classes = []
    permission_classes = []  # todo remove these

    def post(self, request, **kwargs):
        form = billing_forms.ReceivableForm
        return super(SendReceivableView, self).post(request=request, form=form)


class SendPayableView(BaseInvoiceView):
    def post(self, request, **kwargs):
        form = billing_forms.PayableForm
        return super(SendPayableView, self).post(request=request, form=form)
