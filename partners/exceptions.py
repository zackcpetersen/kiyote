from rest_framework.exceptions import APIException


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


class PartnerChannelNotAllowedException(APIException):
    status_code = 409

    def __init__(self, pc, contract_with_channels, channel):
        self.detail = '{} not allowed for {}. {} already has {}'.format(
            channel, pc, contract_with_channels, channel
        )


class PricingTierDoesNotExist(APIException):
    status_code = 409

    def __init__(self, group_name, revenue):
        self.detail = 'No tier range exists for {} in {}'.format(revenue, group_name)


class UniquePricingTierException(APIException):
    status_code = 409

    def __init__(self, pricing_tier):
        self.detail = '{} - {} overlaps another range in {}'.format(
            pricing_tier.lower_bound,
            pricing_tier.upper_bound,
            pricing_tier.pricing_tier_group)


class PricingTierLowerBoundException(APIException):
    status_code = 409

    def __init__(self, pricing_tier):
        self.detail = 'Lower bound ({}) cannot be greater than upper bound ({})'.format(
            pricing_tier.lower_bound, pricing_tier.upper_bound)
