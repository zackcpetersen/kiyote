from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from analytics.api import serializers
from analytics import controllers
from analytics import exceptions as analytics_exceptions
from analytics import forms as analytics_forms


class AuthenticatedAPIView(views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def run_analytics(self, form_data, controller, serializer):
        analytics_data = controller(**form_data)
        analytics_data.generate_queryset()
        serializer = serializer(analytics_data)
        if form_data.get('csv_download'):
            return analytics_data.generate_csv()
        return Response(status=200, data=serializer.data)


class PartnerClientAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.AnalyticsDateForm(request.GET)
        if form.is_valid():
            controller = controllers.PartnerClientAnalyticsController
            serializer = serializers.PartnerClientAnalyticsSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class BuyerClientAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.AnalyticsDateForm(request.GET)
        if form.is_valid():
            controller = controllers.BuyerClientAnalyticsController
            serializer = serializers.BuyerClientAnalyticsSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class PartnerContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.PartnerContractAnalyticsController
            serializer = serializers.PartnerContractAnalyticsSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class BuyerContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.BuyerContractAnalyticsController
            serializer = serializers.BuyerContractAnalyticsSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class CampaignAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.PartnerContractAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.CampaignAnalyticsController
            serializer = serializers.CampaignAnalyticsSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class OfferContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.BuyerContractAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.OfferContractAnalyticsController
            serializer = serializers.OfferContractAnalyticsSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class LeadAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.LeadAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.LeadAnalyticsController
            if form.cleaned_data.get('campaign'):
                serializer = serializers.CampaignLeadAnalyticsSerializer
            if form.cleaned_data.get('offer_contract'):
                serializer = serializers.OfferContractLeadAnalyticsSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class LeadSearchView(AuthenticatedAPIView):
    def get(self, request):
        # Pass emails and ids as a comma-separated list in a string
        # "1, 2, 3" -- and/or -- "test@gmail.com, fake_email@yahoo.com"
        form = analytics_forms.LeadSearchForm(request.GET)
        if form.is_valid():
            serializer = serializers.LeadSearchSerializer(form.cleaned_data)
            if form.cleaned_data.get('csv_download'):
                return self.generate_csv(form.cleaned_data)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)

    def generate_csv(self, form_data):
        if form_data.get('leads'):
            leads = serializers.LeadAnalyticsExportSerializer(form_data['leads'], many=True).data
            headers = leads[0].keys()
            rows = [lead.values() for lead in leads]
            csv_controller = controllers.GenerateCSVController(headers=headers, rows=rows)
            return csv_controller.create_csv()
        raise analytics_exceptions.NoLeadsException()
