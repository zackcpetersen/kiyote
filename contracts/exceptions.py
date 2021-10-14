from rest_framework.exceptions import APIException


class ContractDuplicateFieldException(APIException):
    status_code = 409

    def __init__(self, contract, ancestor, field):
        self.detail = '{} is already being used by {}, which is ' \
                      'related to {}'.format(field, ancestor, contract)


class ContractRelationIsCappedException(Exception):
    def __init__(self, leads_count, cap):
        self.leads_count = leads_count
        self.cap = cap

    def __str__(self):
        return 'Contract Relation: {} - Leads Count: {} - {}'.format(
            self, self.leads_count, self.cap)


class OfferBuyerPartnerContractRequiredException(APIException):
    status_code = 409

    def __init__(self, contract):
        self.detail = '{} must be an Offer, Buyer, or Partner contract, not {}'.format(
            contract, contract.__class__.__name__)


class VerticalRequiredException(APIException):
    status_code = 409

    def __init__(self, contract):
        self.detail = 'Vertical is required for {}'.format(contract)


class InheritedVerticalException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'Child contracts must have same vertical as parents'


class ContractRelationException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'Must pick buyer OR integration for contract relation'


class InvalidContractTypeException(APIException):
    status_code = 409

    def __init__(self, message):
        self.detail = message
