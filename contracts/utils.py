from contracts import constants as contracts_constants
from neutron import utils as neutron_utils


def generate_campaign_code_util(campaign=None):
    campaign_code = neutron_utils.generate_random_value(
        contracts_constants.CAMPAIGN_CODE_LENGTH)
    contract = campaign.contract

    if contract and contract.campaign_code_prefix:
        campaign_code = '{0}-{1}'.format(contract.campaign_code_prefix,
                                         campaign_code)

    try:
        campaign.code = campaign_code
        campaign.save()
    except campaign.DoesNotExist:
        return ''
