from rest_framework.exceptions import APIException


class ContractIsSuppressedException(APIException):
    status_code = 409

    def __init__(self, contract, partner_contract):
        self.detail = '{} - {}'.format(contract, partner_contract)


class ContractFormException(APIException):
    status_code = 409

    def __init__(self, contract, form_errors):
        self.detail = '{} - {}'.format(contract, form_errors)


class ContractDuplicateFieldException(APIException):
    status_code = 409

    def __init__(self, contract, ancestor, field):
        self.detail = '{} is already being used by {}, which is ' \
                      'related to {}'.format(field, ancestor, contract)


class ContractGeoNotAllowedException(APIException):
    status_code = 409

    def __init__(self, contract, geo):
        self.detail = 'No locations allowed for {}. Contract {} has locations'.format(
            geo, contract)


class ContractIsSisterBrand(Exception):
    def __init__(self, contract):
        self.contract = contract

    def __str__(self):
        return 'Contract {} is sister brand of offer id passed in search or ' \
               'previously submitted lead by user email'.format(self.contract)


class ContractIsBelowMinimumRpl(Exception):
    def __init__(self, contract):
        self.contract = contract

    def __str__(self):
        return 'Contract {} is below minimum rpl set in search'.format(
            self.contract)


class BuyerGroupDuplicateLeadException(APIException):
    status_code = 409

    def __init__(self, buyer_group, buyer_contract, email, matching_leads):
        self.detail = 'Lead \'{}\' already exists in Buyer Group {}. Buyer Contract: {}. ' \
                      'All Matching Leads: {}'.format(email,
                                                      buyer_group,
                                                      buyer_contract,
                                                      matching_leads)


class BuyerChannelRestrictedException(APIException):
    status_code = 409

    def __init__(self, partner_contract, buyer_contract):
        self.detail = '{} - {}'.format(partner_contract, buyer_contract)


class BuyerChannelNotAllowedException(APIException):
    status_code = 409

    def __init__(self, buyer_contract, channel):
        self.detail = 'No channels allowed for {}. {} has channels'.format(
            channel, buyer_contract)


class NoChildBuyerGroupAllowedException(APIException):
    status_code = 409

    def __init__(self, contract):
        self.detail = 'Parent contract {} already has a buyer group'.format(contract)


class OfferDataRequiredException(APIException):
    status_code = 409

    def __init__(self, offer_contract):
        self.detail = '{} must have a product_id integer in the offer_data!'.format(offer_contract.name)


class ValidProductRequiredException(APIException):
    status_code = 409

    def __init__(self, product_id):
        self.detail = '{} is not a valid product'.format(product_id)
