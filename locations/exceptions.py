from rest_framework.exceptions import APIException


class InvalidLocationException(APIException):
    status_code = 409

    def __init__(self, location, ancestors):
        self.detail = '{} does not match one or more in {}'.format(location, ancestors)
