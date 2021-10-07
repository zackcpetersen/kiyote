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


class RevenueRequiredException(APIException):
    status_code = 409

    def __init__(self, lead_pk):
        self.detail = 'Revenue and payout are required to calculate margin. Lead: {}'.format(lead_pk)

