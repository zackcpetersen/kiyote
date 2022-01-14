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


class OptionFieldWeightException(APIException):
    status_code = 400

    def __init__(self, total_weight):
        max_weight = 1 - total_weight
        self.detail = {
            'weight': 'Please select a lower weight - total weight for all option fields (including inherited) '
                      'must not exceed 1. The max weight this field can be is {}'.format(max_weight)
        }


class OptionScoreException(APIException):
    status_code = 400

    def __init__(self, total_score):
        max_score = 100 - total_score
        self.detail = 'Please select a lower score - total score for all options must not ' \
                      'exceed 100. The max score this option can be is {}'.format(max_score)


class MultiSelectRadioException(APIException):
    status_code = 409
    default_detail = 'OptionFields with type "Radio" cannot be multi-select. Please choose "Select" instead'


class NameCannotBeChangedException(APIException):
    status_code = 409

    def __init__(self, value):
        self.detail = 'Name for BaseField {} cannot be changed since name_mutable is false.'.format(value)
