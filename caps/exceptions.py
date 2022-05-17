from rest_framework.exceptions import APIException


class ContractIsCappedException(APIException):
    status_code = 409

    def __init__(self, contract, leads_count, cap):
        self.title = 'Capped Exception'
        self.detail = '{} - Leads Count: {} - {}'.format(
            contract, leads_count, cap)
