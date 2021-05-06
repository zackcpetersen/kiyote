from rest_framework.exceptions import APIException


class ApiIntegrationChannelRestrictedException(APIException):
    status_code = 409

    def __init__(self, partner_contract, api_contract):
        self.detail = 'Partner Contract {} is not associated with a channel for {}'.format(
            partner_contract, api_contract)
