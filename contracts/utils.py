from contracts import constants as contracts_constants
from neutron import utils as neutron_utils


def generate_campaign_code_util(campaign):
    campaign_code = neutron_utils.generate_random_value(
        contracts_constants.CAMPAIGN_CODE_LENGTH)
    code_prefix = campaign.code_prefix
    contract = campaign.contract

    if contract and code_prefix:
        campaign_code_complete = '{}-{}'.format(code_prefix, campaign_code)
        return campaign_code_complete
