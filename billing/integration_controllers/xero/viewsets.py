import requests

from rest_framework import views
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from billing.integration_controllers.xero.forms import XeroAuthenticationForm
from billing.integration_controllers.xero import constants as xero_constants
from billing.integration_controllers.xero import serializers as xero_serializers
from billing.integration_controllers.xero.xero_controller import XeroIntegrationController

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from billing.integration_controllers.xero.xero_controller import XeroIntegrationController
from billing.integration_controllers.xero.test_xero_controller import TestXeroController


class XeroRedirectView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        # https://developer.xero.com/documentation/guides/oauth2/auth-flow#3-exchange-the-code
        form = XeroAuthenticationForm(request.GET)
        if form.is_valid():
            integration = form.cleaned_data['integration']
            controller = eval(integration.controller)(form_data={'integration': integration, 'invoices': []})
            headers = controller.create_headers(integration.client_id, integration.client_secret)
            data = {'grant_type': 'authorization_code',
                    'code': form.cleaned_data['code'],
                    'redirect_uri': integration.redirect_url}
            response = controller.post(xero_constants.XERO_REQUEST_AUTHORIZATION_URL,
                                       headers=headers, data=data)
            parsed_response = controller.parse_response(response, integration, 'XeroRedirectView.get')

            integration.access_token = parsed_response.get('access_token')
            integration.refresh_token = parsed_response.get('refresh_token')
            expires = controller.get_token_expiration(parsed_response.get('expires_in'))
            integration.access_token_expires = expires
            integration.save()

            serializer_data = {'success': True, 'message': 'Please try your invoice request again'}
            serializer = xero_serializers.XeroSuccessfulAutheniticationSerializer(serializer_data)
            return Response(status=200, data=serializer.data)
