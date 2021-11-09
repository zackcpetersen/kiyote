import requests
from django.db import models
from django.db.models.signals import pre_save
from django.dispatch import receiver

from partners.exceptions import PartnerChannelNotAllowedException
from partners.exceptions import PartnerContractIsSuppressedException


@receiver(pre_save, sender='partners.PartnerContract')
def check_partner_contract_family_channels(sender, instance, **kwargs):
    # TODO refactor to post save and delete channel if necessary
    if instance.pk and instance.channel:
        contract_with_channels = instance.get_family().filter(
            channel__isnull=False).exclude(pk=instance.pk).distinct()
        if contract_with_channels:
            raise PartnerChannelNotAllowedException(
                instance, contract_with_channels.first(), instance.channel)


pre_save.connect(check_partner_contract_family_channels, sender='partners.PartnerContract')


class PartnerContractSuppressionMixin:
    def is_suppressed(self, buyer_contract):
        if self.contract_relations.filter(
                buyer_contract=buyer_contract, suppressed=True).exists():
            return True, [PartnerContractIsSuppressedException(
                self, buyer_contract)]
        return False, []


class PartnerContractPingBackMixin(models.Model):
    ping_back_url = models.URLField(
        null=True, blank=True,
        help_text='Fields available: [LEAD_ID, CAMPAIGN, '
                  'STATUS, PAYOUT, SUB_CAMPAIGN, SUB_CAMPAIGN_2]')

    class Meta:
        abstract = True

    def ping_back(self, lead):
        ping_back_data = {
            'LEAD_ID': lead.pk,
            'CAMPAIGN': lead.campaign.code,
            'STATUS': 'successful' if lead.sold_at else 'failed',
            'PAYOUT': lead.payout,
            'SUB_CAMPAIGN': lead.lead_data.get('sub_campaign'),
            'SUB_CAMPAIGN_2': lead.lead_data.get('sub_campaign_2')
        }

        if self.ping_back_url:
            formatted_url = self.ping_back_url.format(ping_back_data)
            response = requests.get(formatted_url)
            return True, response
        else:
            return False, []
