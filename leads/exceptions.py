from rest_framework.exceptions import APIException


class LeadEmailIsTestException(APIException):
    status_code = 409

    def __init__(self, email):
        self.detail = 'Lead with email: {} is test'.format(email)


class RegexPieceIntegrityError(APIException):
    status_code = 409

    def __init__(self, error):
        self.detail = error


class SubmissionException(APIException):
    status_code = 409

    def __init__(self, message):
        self.detail = str(message)


class MultipleDateSet(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'Can only set sold_at, rejected_at, or returned_at one at a time.'


class ValidateException(APIException):
    status_code = 409

    def __init__(self, message):
        self.detail = message

