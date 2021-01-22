from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework import views
from rest_framework.response import Response

from analytics.api.serializers import AnalyticsLeadSerializer
from analytics.controllers import AnalyticsQueryset
from analytics.forms import AnalyticsForm


class AnalyticsView(views.APIView):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        form = AnalyticsForm(request.GET)
        if form.is_valid():
            queryset = AnalyticsQueryset(start_date=form.cleaned_data.get('start_date'),
                                         end_date=form.cleaned_data.get('end_date'),
                                         # partners=form.cleaned_data.get('partners'),
                                         # buyers=form.cleaned_data.get('buyers')
                                         )
            queryset.run_analytics()
            serializer = AnalyticsLeadSerializer(queryset)
            return Response(status=200, data=serializer.data)

        return Response(status=400, data=form.errors)
