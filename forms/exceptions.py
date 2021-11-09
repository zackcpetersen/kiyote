from rest_framework.exceptions import APIException


class VerticalOrApiOrBuyerOrOfferContractRequiredException(APIException):
    status_code = 409

    def __init__(self, form):
        self.detail = '{} must be related to a vertical, api, buyer or offer contract'.format(form)


class InvalidInjectedFieldTypeException(APIException):
    status_code = 409

    def __init__(self, type):
        self.detail = '{} is not an Injected Field Type'.format(type)


class AdditionalContentFieldRequiredException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'You must select a hidden field to embed!'


class FieldDoesNotExistException(APIException):
    status_code = 409

    def __init__(self, value):
        self.detail = '{} is not a valid option'.format(value)
