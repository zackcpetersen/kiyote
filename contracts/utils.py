from contracts import constants as contracts_constants
from neutron import utils as neutron_utils
from partners.models import Campaign


def generate_campaign_code(contract=None):
    campaign_code = neutron_utils.generate_random_value(
        contracts_constants.CAMPAIGN_CODE_LENGTH)

    if contract and contract.campaign_code_prefix:
        campaign_code = '{0}-{1}'.format(contract.campaign_code_prefix,
                                         campaign_code)

    try:
        Campaign.objects.get(campaign_code=campaign_code)
    except Campaign.DoesNotExist:
        return ''
