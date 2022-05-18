from rest_framework.exceptions import APIException


class ApiIntegrationChannelRestrictedException(APIException):
    status_code = 409

    def __init__(self, partner_contract, integration_contract):
        self.title = 'Partner Contract Channel Exception'
        self.detail = 'Partner Contract {} is not associated with a channel for {}'.format(
            partner_contract, integration_contract)


class DuplicateOrderException(APIException):
    status_code = 409

    def __init__(self, duplicated_orders):
        self.title = 'Duplicate Api Order Numbers'
        self.detail = 'The following contracts have duplicate order numbers: {}'.format(
            duplicated_orders)


class FormInvalidException(APIException):
    status_code = 409

    def __init__(self, contract, form_errors):
        self.title = 'Invalid Form'
        self.detail = form_errors
