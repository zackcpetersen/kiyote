from rest_framework.exceptions import APIException


class ControllerFormException(APIException):
    status_code = 409

    def __init__(self, form_errors):
        self.detail = form_errors
