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
            queryset = controllers.PartnerClientQuerysetController(
                start_date=form.cleaned_data['start_date'],
                end_date=form.cleaned_data['end_date'])
            queryset.generate_queryset()
            serializer = serializers.PartnerClientAnalyticsSerializer(queryset)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BuyerClientAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.AnalyticsDateForm(request.GET)
        if form.is_valid():
            queryset = controllers.BuyerClientQuerysetController(
                start_date=form.cleaned_data['start_date'],
                end_date=form.cleaned_data['end_date'])
            queryset.generate_queryset()
            serializer = serializers.BuyerClientAnalyticsSerializer(queryset)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class PartnerContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.PartnerContractQuerysetController(
                start_date=form.cleaned_data['start_date'],
                end_date=form.cleaned_data['end_date'],
                client=form.cleaned_data['client'])
            queryset.generate_queryset()
            serializer = serializers.PartnerContractAnalyticsSerializer(queryset)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class BuyerContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.ClientAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.BuyerContractQuerysetController(
                start_date=form.cleaned_data['start_date'],
                end_date=form.cleaned_data['end_date'],
                client=form.cleaned_data['client'])
            queryset.generate_queryset()
            serializer = serializers.BuyerContractAnalyticsSerializer(queryset)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class CampaignAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.PartnerContractAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.CampaignQuerysetController(
                start_date=form.cleaned_data['start_date'],
                end_date=form.cleaned_data['end_date'],
                partner_contract=form.cleaned_data['partner_contract'])
            queryset.generate_queryset()
            serializer = serializers.CampaignAnalyticsSerializer(queryset)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class OfferContractAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.BuyerContractAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.OfferContractQuerysetController(
                start_date=form.cleaned_data['start_date'],
                end_date=form.cleaned_data['end_date'],
                buyer_contract=form.cleaned_data['buyer_contract'])
            queryset.generate_queryset()
            serializer = serializers.OfferContractAnalyticsSerializer(queryset)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class LeadAnalyticsView(AuthenticatedAPIView):
    def get(self, request):
        form = analytics_forms.LeadAnalyticsForm(request.GET)
        if form.is_valid():
            queryset = controllers.LeadQuerysetController(
                campaign=form.cleaned_data.get('campaign'),
                offer_contract=form.cleaned_data.get('offer_contract'))
            queryset.generate_queryset()
            serializer = serializers.LeadAnalyticsSerializer(queryset)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)


class LeadSearchView(AuthenticatedAPIView):
    def post(self, request):
        form = analytics_forms.LeadSearchForm(request.data)
        if form.is_valid():
            serializer = serializers.LeadModelSerializer(form.cleaned_data['leads'], many=True)
            return Response(status=200, data=serializer.data)
        return Response(status=400, data=form.errors)
