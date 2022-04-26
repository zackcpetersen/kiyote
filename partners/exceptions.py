from rest_framework.exceptions import APIException


class PartnerExceptionPingBackNotFound(APIException):
    status_code = 409

    def __init__(self, campaign):
        self.detail = '{} - {}'.format(campaign.contract, campaign)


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
