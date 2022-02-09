from rest_framework import views
from rest_framework.response import Response

from analytics.api import serializers
from analytics import controllers
from analytics import forms as analytics_forms


class AnalyticsBaseAPIView(views.APIView):
    def run_analytics(self, form_data, controller, serializer):
        analytics_data = controller(**form_data)
        analytics_data.generate_queryset()
        serializer = serializer(analytics_data,
                                start_date=form_data.get('start_date'),
                                end_date=form_data.get('end_date'))
        if form_data.get('csv_download'):
            return analytics_data.generate_csv()
        return Response(status=200, data=serializer.data)

    def get(self, request, form, controller, serializer):
        form = form(request.GET)
        if form.is_valid():
            form_data = {**form.cleaned_data, 'user': request.user}
            return self.run_analytics(form_data, controller, serializer)
        return Response(status=400, data=form.errors)


class PartnerClientAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.AnalyticsDateForm
        controller = controllers.PartnerClientAnalyticsController
        serializer = serializers.ClientSerializer
        return super(PartnerClientAnalyticsView, self).get(request, form, controller, serializer)


class BuyerClientAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.AnalyticsDateForm
        controller = controllers.BuyerClientAnalyticsController
        serializer = serializers.ClientSerializer
        return super(BuyerClientAnalyticsView, self).get(request, form, controller, serializer)


class IntegrationClientAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.AnalyticsDateForm
        controller = controllers.IntegrationClientAnalyticsController
        serializer = serializers.ClientSerializer
        return super(IntegrationClientAnalyticsView, self).get(request, form, controller, serializer)


class PartnerContractAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.ClientAnalyticsForm
        controller = controllers.PartnerContractAnalyticsController
        serializer = serializers.ContractSerializer
        return super(PartnerContractAnalyticsView, self).get(request, form, controller, serializer)


class BuyerContractAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.ClientAnalyticsForm
        controller = controllers.BuyerContractAnalyticsController
        serializer = serializers.ContractSerializer
        return super(BuyerContractAnalyticsView, self).get(request, form, controller, serializer)


class IntegrationContractAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.ClientAnalyticsForm
        controller = controllers.IntegrationContractAnalyticsController
        serializer = serializers.ContractSerializer
        return super(IntegrationContractAnalyticsView, self).get(request, form, controller, serializer)


class CampaignAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.PartnerContractAnalyticsForm
        controller = controllers.CampaignAnalyticsController
        serializer = serializers.CampaignSerializer
        return super(CampaignAnalyticsView, self).get(request, form, controller, serializer)


class OfferContractAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.BuyerContractAnalyticsForm
        controller = controllers.OfferContractAnalyticsController
        serializer = serializers.OfferContractAnalyticsSerializer
        return super(OfferContractAnalyticsView, self).get(request, form, controller, serializer)


class LeadAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.LeadAnalyticsForm(request.GET)
        controller = controllers.LeadAnalyticsController
        if form.is_valid():
            if form.cleaned_data.get('campaign'):
                serializer = serializers.CampaignLeadSerializerizer
            if form.cleaned_data.get('offer_contract'):
                serializer = serializers.OfferContractLeadSerializer
            if form.cleaned_data.get('integration_contract'):
                serializer = serializers.IntegrationContractLeadSerializer
            form = analytics_forms.LeadAnalyticsForm
            return super(LeadAnalyticsView, self).get(request, form, controller, serializer)
        return Response(status=400, data=form.errors)


class LeadSearchView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        # Pass emails and ids as a comma-separated list in a string
        # "1, 2, 3" -- and/or -- "test@gmail.com, fake_email@yahoo.com"
        form = analytics_forms.LeadSearchForm
        serializer = serializers.LeadSearchSerializer
        controller = controllers.LeadSearchController
        return super(LeadSearchView, self).get(request, form, controller, serializer)


class DashboardIntegrationContractView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.AnalyticsDateForm
        controller = controllers.DashboardIntegrationController
        serializer = serializers.DashboardBaseContractSerializer
        return super(DashboardIntegrationContractView, self).get(request, form, controller, serializer)


class DashboardPartnerContractView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.AnalyticsDateForm
        controller = controllers.DashboardPartnerContractController
        serializer = serializers.DashboardBaseContractSerializer
        return super(DashboardPartnerContractView, self).get(request, form, controller, serializer)


class DashboardBuyerContractView(AnalyticsBaseAPIView):
    def get(self, request, **kwargs):
        form = analytics_forms.AnalyticsDateForm
        controller = controllers.DashboardBuyerContractController
        serializer = serializers.DashboardBaseContractSerializer
        return super(DashboardBuyerContractView, self).get(request, form, controller, serializer)
