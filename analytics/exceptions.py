from rest_framework.exceptions import APIException


class NoLeadsException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'There must be leads for an export'


class IntegerRequiredException(APIException):
    status_code = 409

    def __init__(self, value):
        self.detail = '{} must be an integer'.format(value)
