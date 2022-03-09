from contracts.preprocessors.base_preprocessor import BasePreprocessor


class ProtonPreprocessor(BasePreprocessor):
    def process(self, lead, *args, **kwargs):
        return {
            'LEAD_ID': lead.pk,
            'CAMPAIGN': lead.campaign.code,
            'STATUS': 'successful' if lead.sold_at else 'failed',
            'PAYOUT': lead.payout,
            'SUB_CAMPAIGN': lead.lead_data.get('sub_campaign'),
            'SUB_CAMPAIGN_2': lead.lead_data.get('sub_campaign_2')
        }
