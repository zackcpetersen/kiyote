from rest_framework.exceptions import APIException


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
