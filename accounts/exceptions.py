from rest_framework.exceptions import APIException


class ChangePasswordException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'Please only reset password through specific password reset endpoint - /api/reset-password/'


class ClientRequiredException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'Client is required for non-admin users'
