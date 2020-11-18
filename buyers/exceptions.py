class BuyerContractException(Exception):
    pass


class BuyerContractIsCappedException(BuyerContractException):
    def __init__(self, contract, leads_count, cap):
        self.contract = contract
        self.leads_count = leads_count
        self.cap = cap

    def __str__(self):
        return '{} - Leads Count: {} - {}'.format(self.contract,
                                                  self.leads_count,
                                                  self.cap)


class BuyerContractIsSuppressedException(BuyerContractException):
    def __init__(self, buyer_contract, partner_contract):
        self.buyer_contract = buyer_contract
        self.partner_contract = partner_contract

    def __str__(self):
        return '{} - {}'.format(self.buyer_contract, self.partner_contract)


class BuyerContractFormException(BuyerContractException):
    def __init__(self, buyer_contract, form_errors):
        self.buyer_contract = buyer_contract
        self.form_errors = form_errors

    def __str__(self):
        return '{} - {}'.format(self.buyer_contract, self.form_errors)


class BuyerContractDuplicateFieldException(BuyerContractFormException):
    def __init__(self, buyer_contract, ancestor, field):
        self.buyer_contract = buyer_contract
        self.ancestor = ancestor
        self.field = field

    def __str__(self):
        return '{} - {} - {}'.format(self.buyer_contract, self.ancestor, self.field)


class BuyerContractGeoNotAllowedException(BuyerContractException):
    def __init__(self, buyer_contract, geo):
        self.geo = geo
        self.buyer_contract = buyer_contract

    def __str__(self):
        return 'No locations allowed for {}. Contract {} has locations'.format(
            self.geo, self.buyer_contract)


class BuyerGroupDuplicateLeadException(BuyerContractException):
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


class BuyerChannelRestrictedException(BuyerContractException):
    def __init__(self, partner_contract, buyer_contract):
        self.partner_contract = partner_contract
        self.buyer_contract = buyer_contract

    def __str__(self):
        return '{} - {}'.format(self.partner_contract, self.buyer_contract)


class BuyerChannelNotAllowedException(BuyerContractException):
    def __init__(self, buyer_contract, channel):
        self.buyer_contract = buyer_contract
        self.channel = channel

    def __str__(self):
        return 'No channels allowed for {}. {} has channels'.format(self.channel,
                                                                    self.buyer_contract)


class NoChildBuyerGroupAllowedException(BuyerContractException):
    def __init__(self, contract):
        self.contract = contract

    def __str__(self):
        return 'Parent contract {} already has a buyer group'.format(self.contract)
