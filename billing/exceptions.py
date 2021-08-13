from rest_framework.exceptions import APIException


class IntegrationErrorException(APIException):
    status_code = 409

    def __init__(self, integration_error):
        self.detail = 'An error occurred, please reach out to a Proton resource ' \
                      'with this integration error id: {}'.format(integration_error.pk)
