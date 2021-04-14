from rest_framework.exceptions import APIException


class ContractException(Exception):
    pass


class ContractIsSuppressedException(ContractException):
    def __init__(self, contract, partner_contract):
        self.contract = contract
        self.partner_contract = partner_contract

    def __str__(self):
        return '{} - {}'.format(self.contract, self.partner_contract)


class ContractFormException(ContractException):
    def __init__(self, contract, form_errors):
        self.contract = contract
        self.form_errors = form_errors

    def __str__(self):
        return '{} - {}'.format(self.contract, self.form_errors)


class ContractDuplicateFieldException(ContractFormException):
    def __init__(self, contract, ancestor, field):
        self.contract = contract
        self.ancestor = ancestor
        self.field = field

    def __str__(self):
        return '{} - {} - {}'.format(self.contract, self.ancestor, self.field)


class ContractGeoNotAllowedException(ContractException):
    def __init__(self, contract, geo):
        self.geo = geo
        self.contract = contract

    def __str__(self):
        return 'No locations allowed for {}. Contract {} has locations'.format(
            self.geo, self.contract)


class ContractIsSisterBrand(ContractException):
    def __init__(self, contract):
        self.contract = contract

    def __str__(self):
        return 'Contract {} is sister brand of offer id passed in search or ' \
               'previously submitted lead by user email'.format(self.contract)


class ContractIsBelowMinimumRpl(ContractException):
    def __init__(self, contract):
        self.contract = contract

    def __str__(self):
        return 'Contract {} is below minimum rpl set in search'.format(
            self.contract)


class BuyerGroupDuplicateLeadException(ContractException):
    def __init__(self, buyer_group, buyer_contract, email, matching_leads):
        self.buyer_group = buyer_group
        self.buyer_contract = buyer_contract
        self.email = email
        self.matching_leads = matching_leads

    def __str__(self):
        return 'Lead \'{}\' already exists in Buyer Group {}. Buyer Contract: {}. All ' \
               'Matching Leads: {}'.format(self.email,
                                           self.buyer_group,
                                           self.buyer_contract,
                                           self.matching_leads)


class BuyerChannelRestrictedException(ContractException):
    def __init__(self, partner_contract, buyer_contract):
        self.partner_contract = partner_contract
        self.buyer_contract = buyer_contract

    def __str__(self):
        return '{} - {}'.format(self.partner_contract, self.buyer_contract)


class BuyerChannelNotAllowedException(ContractException):
    def __init__(self, buyer_contract, channel):
        self.buyer_contract = buyer_contract
        self.channel = channel

    def __str__(self):
        return 'No channels allowed for {}. {} has channels'.format(self.channel,
                                                                    self.buyer_contract)


class NoChildBuyerGroupAllowedException(ContractException):
    def __init__(self, contract):
        self.contract = contract

    def __str__(self):
        return 'Parent contract {} already has a buyer group'.format(self.contract)


class OfferDataRequiredException(APIException):
    status_code = 409

    def __init__(self, offer_contract):
        self.detail = '{} must have a product_id integer in the offer_data!'.format(offer_contract.name)


class ValidProductRequiredException(APIException):
    status_code = 409

    def __init__(self, product_id):
        self.detail = '{} is not a valid product'.format(product_id)
