from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from accounts.permissions import IsAdmin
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


class PartnerClientAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request):
        form = analytics_forms.AnalyticsDateForm(request.GET)
        if form.is_valid():
            controller = controllers.PartnerClientAnalyticsController
            serializer = serializers.ClientSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class BuyerClientAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request):
        form = analytics_forms.AnalyticsDateForm(request.GET)
        if form.is_valid():
            controller = controllers.BuyerClientAnalyticsController
            serializer = serializers.ClientSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class PartnerContractAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.PartnerContractAnalyticsController
            serializer = serializers.ContractSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class BuyerContractAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.BuyerContractAnalyticsController
            serializer = serializers.ContractSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class CampaignAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request):
        form = analytics_forms.PartnerContractAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.CampaignAnalyticsController
            serializer = serializers.CampaignSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class OfferContractAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request):
        form = analytics_forms.BuyerContractAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.OfferContractAnalyticsController
            serializer = serializers.OfferContractSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class LeadAnalyticsView(AnalyticsBaseAPIView):
    def get(self, request):
        form = analytics_forms.LeadAnalyticsForm(request.GET)
        if form.is_valid():
            controller = controllers.LeadAnalyticsController
            if form.cleaned_data.get('campaign'):
                serializer = serializers.CampaignLeadSerializerizer
            if form.cleaned_data.get('offer_contract'):
                serializer = serializers.OfferContractLeadSerializer
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)


class LeadSearchView(AnalyticsBaseAPIView):
    def get(self, request):
        # Pass emails and ids as a comma-separated list in a string
        # "1, 2, 3" -- and/or -- "test@gmail.com, fake_email@yahoo.com"
        form = analytics_forms.LeadSearchForm(request.GET)
        if form.is_valid():
            serializer = serializers.LeadSearchSerializer
            controller = controllers.LeadSearchController
            return self.run_analytics(form.cleaned_data, controller, serializer)
        return Response(status=400, data=form.errors)
