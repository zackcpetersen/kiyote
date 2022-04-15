import requests
from django.db import models
from django.db.models.signals import pre_save
from django.dispatch import receiver

from partners.exceptions import PartnerChannelNotAllowedException
from partners.exceptions import PartnerContractIsSuppressedException
from partners.preprocessors import *
from partners.response_parsers import *


@receiver(pre_save, sender='partners.PartnerContract')
def check_partner_contract_family_channels(sender, instance, **kwargs):
    if instance.pk and instance.channel:
        contract_with_channels = instance.get_family().filter(
            channel__isnull=False).exclude(pk=instance.pk).distinct()
        if contract_with_channels:
            raise PartnerChannelNotAllowedException(
                instance, contract_with_channels.first(), instance.channel)


pre_save.connect(check_partner_contract_family_channels, sender='partners.PartnerContract')


class PartnerContractPingBackMixin(models.Model):
    ping_back_url = models.URLField(
        null=True, blank=True,
        help_text='Fields available: [LEAD_ID, CAMPAIGN, '
                  'STATUS, PAYOUT, SUB_CAMPAIGN, SUB_CAMPAIGN_2]')
    response_parser = models.CharField(max_length=255, blank=True, null=True, choices=PARTNER_RESPONSE_PARSERS)
    preprocessor = models.CharField(max_length=255, blank=True, null=True,
                                    choices=PARTNER_PREPROCESSORS)

    class Meta:
        abstract = True

    def ping_back(self, lead):

        if self.preprocessor:
            ping_back_data = eval(self.preprocessor)().process(lead)
        else:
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
            if self.response_parser:
                response = eval(self.response_parser)().parse(response)
            return True, response
        else:
            return False, []


class PartnerContractChannelMixin(models.Model):
    channel = models.ForeignKey('partners.Channel',
                                on_delete=models.PROTECT,
                                null=True, blank=True)

    class Meta:
        abstract = True

    @property
    def inherited_channel_contract(self):
        contract_with_channel = self.get_ancestors(
            include_self=True).filter(channel__isnull=False).first()
        return contract_with_channel or self
