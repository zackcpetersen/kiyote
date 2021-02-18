from rest_framework.exceptions import APIException


class NoLeadsException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'There must be leads for an export'
