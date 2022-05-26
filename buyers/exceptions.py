from rest_framework.exceptions import APIException


class ContractIsSuppressedException(APIException):
    status_code = 409

    def __init__(self, contract, partner_contract):
        self.title = 'Suppressed Exception'
        self.detail = '{} - {}'.format(contract, partner_contract)


class ContractFormException(APIException):
    status_code = 409

    def __init__(self, contract, form_errors):
        self.title = 'Form Exception'
        self.detail = '{} - {}'.format(contract, form_errors)


class ContractGeoNotAllowedException(APIException):
    status_code = 409

    def __init__(self, contract, geo):
        self.detail = 'No locations allowed for {}. Contract {} has locations'.format(
            geo, contract)


class ContractIsSisterBrand(Exception):
    def __init__(self, contract):
        self.title = 'Sister Brand Exception'
        self.contract = contract

    def __str__(self):
        return 'Contract {} is sister brand of offer id passed in search or ' \
               'previously submitted lead by user email'.format(self.contract)


class ContractIsBelowMinimumRpl(Exception):
    def __init__(self, contract):
        self.title = 'Below Minimum Rpl Exception'
        self.contract = contract

    def __str__(self):
        return 'Contract {} is below minimum rpl set in search'.format(
            self.contract)


class BuyerGroupDuplicateLeadException(APIException):
    status_code = 409

    def __init__(self, buyer_group, buyer_contract, email, matching_leads):
        self.title = 'Buyer Group Duplicate Lead Exception'
        self.detail = 'Lead \'{}\' already exists in Buyer Group {}. Buyer Contract: {}. ' \
                      'All Matching Leads: {}'.format(email,
                                                      buyer_group,
                                                      buyer_contract,
                                                      matching_leads)


class BuyerChannelRestrictedException(APIException):
    status_code = 409

    def __init__(self, buyer_contract, partner_contract):
        self.title = 'Channel Exception'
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
        self.detail = '{} must have a product_id integer in the offer_data.'.format(offer_contract.name)


class ValidProductRequiredException(APIException):
    status_code = 409

    def __init__(self, product_id):
        self.detail = '{} is not a valid product.'.format(product_id)


class AncestorInheritGeosException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'Cannot set inherit_geos to True if an ancestor has inherit_geos False.'


class FormScoreException(APIException):
    status_code = 409

    def __init__(self, offer_contract, form_score):
        self.title = 'Form Score Exception'
        self.detail = 'Score: {} is less than required minimum score: {}.'.format(form_score, offer_contract.minimum_score)


class MinimumScoreException(APIException):
    status_code = 409

    def __init__(self, contract):
        self.detail = 'Contract: {} must have at least 1 option field with a weight and 1 ' \
                      'option with a score before you can set a minimum score'.format(contract)


class BuyerProductRequiredException(APIException):
    status_code = 409

    def __init__(self):
        self.detail = 'Buyer contract or Product is required for this view.'
