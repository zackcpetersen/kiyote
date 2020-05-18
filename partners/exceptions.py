class PartnerContractException(Exception):
    pass


class PartnerContractIsCappedException(PartnerContractException):
    def __init__(self, contract, leads_count, cap):
        self.contract = contract
        self.leads_count = leads_count
        self.cap = cap

    def __str__(self):
        return '{} - Leads Count: {} - {}'.format(self.contract,
                                                  self.leads_count,
                                                  self.cap)


class PartnerContractIsSuppressedException(PartnerContractException):
    def __init__(self, partner_contract, buyer_contract):
        self.partner_contract = partner_contract
        self.buyer_contract = buyer_contract

    def __str__(self):
        return '{} - {}'.format(self.partner_contract, self.buyer_contract)


class PartnerExceptionPingBackNotFound(PartnerContractException):
    def __init__(self, campaign):
        self.partner_contract = campaign.partner_contract
        self.campaign = campaign

    def __str__(self):
        return '{} - {}'.format(self.partner_contract, self.campaign)


class PartnerChannelNotAllowedException(PartnerContractException):
    def __init__(self, partner_contract, channel):
        self.partner_contract = partner_contract
        self.channel = channel

    def __str__(self):
        return 'No channels allowed for {}. {} has channels'.format(self.channel,
                                                                    self.partner_contract)


class PricingTierDoesNotExist(PartnerContractException):
    def __init__(self, group_name, revenue):
        self.group_name = group_name
        self.revenue = revenue

    def __str__(self):
        return 'No tier range exists for {} in {}'.format(self.revenue, self.group_name)
