from rest_framework import viewsets, views
from rest_framework.authentication import SessionAuthentication, \
    TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from integrations.api import serializers as integration_serializers
# TODO change structure of this dir to be able to import *
from integrations.controllers.leadhoop.controller import LeadHoopController
from integrations import forms as api_forms
from integrations import models as api_models


# TODO this will go - just for testing
class ApiSearchView(views.APIView):
    def post(self, request):
        form = api_forms.ApiSearchForm(request.data)
        if form.is_valid():
            api_integration = form.cleaned_data['contract'].apiintegration.api_name
            data = {**request.data, **form.cleaned_data}
            controller = eval(api_integration.controller)(data)
            data = controller.parsed_response if controller.parsed_response else controller.errors
            # TODO update response
            return Response(status=200, data=data)
        return Response(status=400, data=form.errors)


class ApiIntegrationViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = api_models.ApiIntegration.objects.all()
    serializer_class = integration_serializers.ApiIntegrationSerializer


class ApiIntegrationContractViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication, TokenAuthentication]
    permission_classes = [IsAuthenticated]

    queryset = api_models.ApiIntegrationContract.objects.all()
    serializer_class = integration_serializers.ApiIntegrationContractSerializer
