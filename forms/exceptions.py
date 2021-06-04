from rest_framework.exceptions import APIException


class BuyerOrOfferContractRequiredException(APIException):
    status_code = 409

    def __init__(self, form):
        self.detail = '{} must be related to a buyer or offer contract'.format(form)


class InvalidInjectedFieldTypeException(APIException):
    status_code = 409

    def __init__(self, type):
        self.detail = '{} is not an Injected Field Type'.format(type)
