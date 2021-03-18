from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from analytics.api import serializers
from analytics import controllers
from analytics import forms as analytics_forms


class AuthenticatedAPIView(views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]


class PartnerClientAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.AnalyticsDateForm(request.GET)
        if form.is_valid():
            queryset = controllers.PartnerClientAnalyticsController(**form.cleaned_data)
            queryset.generate_queryset()
            serializer = serializers.PartnerClientAnalyticsSerializer(queryset)
            if form.cleaned_data.get('csv_download'):
                return queryset.generate_csv()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BuyerClientAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.AnalyticsDateForm(request.GET)
        if form.is_valid():
            queryset = controllers.BuyerClientAnalyticsController(**form.cleaned_data)
            queryset.generate_queryset()
            serializer = serializers.BuyerClientAnalyticsSerializer(queryset)
            if form.cleaned_data.get('csv_download'):
                return queryset.generate_csv()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class PartnerContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.PartnerContractAnalyticsController(**form.cleaned_data)
            queryset.generate_queryset()
            serializer = serializers.PartnerContractAnalyticsSerializer(queryset)
            if form.cleaned_data.get('csv_download'):
                return queryset.generate_csv()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BuyerContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.BuyerContractAnalyticsController(**form.cleaned_data)
            queryset.generate_queryset()
            serializer = serializers.BuyerContractAnalyticsSerializer(queryset)
            if form.cleaned_data.get('csv_download'):
                return queryset.generate_csv()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CampaignAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.PartnerContractAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.CampaignAnalyticsController(**form.cleaned_data)
            queryset.generate_queryset()
            serializer = serializers.CampaignAnalyticsSerializer(queryset)
            if form.cleaned_data.get('csv_download'):
                return queryset.generate_csv()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class OfferContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.BuyerContractAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.OfferContractAnalyticsController(**form.cleaned_data)
            queryset.generate_queryset()
            serializer = serializers.OfferContractAnalyticsSerializer(queryset)
            if form.cleaned_data.get('csv_download'):
                return queryset.generate_csv()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class LeadAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.LeadAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.LeadAnalyticsController(**form.cleaned_data)
            queryset.generate_queryset()
            if form.cleaned_data.get('campaign'):
                serializer = serializers.CampaignLeadAnalyticsSerializer(queryset)
            if form.cleaned_data.get('offer_contract'):
                serializer = serializers.OfferContractLeadAnalyticsSerializer(queryset)
            if form.cleaned_data.get('csv_download'):
                return queryset.generate_csv()
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class LeadSearchView(AuthenticatedAPIView):
    def post(self, request):
        # Pass emails and ids as a comma-separated list in a string
        # "1, 2, 3" -- and/or -- "test@gmail.com, fake_email@yahoo.com"
        form = analytics_forms.LeadSearchForm(request.data)
        if form.is_valid():
            serializer = serializers.LeadSearchSerializer(form.cleaned_data)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
