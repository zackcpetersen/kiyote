from django.db import models

from contracts.models import Contract
from neutron.mixins import TimestampMixin
from partners import constants as partner_constants
from partners.exceptions import PricingTierDoesNotExist
from partners.mixins import PartnerContractPingBackMixin, \
    PartnerContractSuppressionMixin, PartnerContractCapsMixin


class Channel(models.Model):
    name = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return '{}'.format(self.name)


class PartnerContract(PartnerContractCapsMixin,
                      PartnerContractSuppressionMixin,
                      PartnerContractPingBackMixin,
                      Contract):

    channel = models.ForeignKey('partners.Channel', on_delete=models.PROTECT,
                                null=True, blank=True)
    pricing_tier_group = models.ForeignKey('partners.PricingTierGroup',
                                           on_delete=models.SET_NULL,
                                           null=True, blank=True)

    def __str__(self):
        return '{} ({})'.format(self.name, self.pk)


class Campaign(TimestampMixin, models.Model):
    contract = models.ForeignKey(PartnerContract, on_delete=models.PROTECT)

    name = models.CharField(max_length=255, verbose_name='Campaign Name')
    code = models.CharField(max_length=255, verbose_name='Campaign Code')

    @property
    def client(self):
        return self.contract.client.pk

    def __str__(self):
        return 'Campaign {}'.format(self.name)


class Channel(models.Model):
    name = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return '{}'.format(self.name)


class PricingTierGroup(models.Model):
    name = models.CharField(max_length=150, unique=True)

    def __str__(self):
        return self.name

    def get_applicable_tier(self, revenue):
        try:
            tier = self.pricingtier_set.get(lower_bound__lte=revenue,
                                            upper_bound__gte=revenue)
            return tier
        except PricingTier.DoesNotExist:
            raise PricingTierDoesNotExist(self.name, revenue)


class PricingTier(models.Model):
    pricing_tier_group = models.ForeignKey('partners.PricingTierGroup',
                                           on_delete=models.PROTECT)
    lower_bound = models.DecimalField(max_digits=5, decimal_places=2)
    upper_bound = models.DecimalField(max_digits=5, decimal_places=2)
    payout = models.DecimalField(max_digits=5, decimal_places=2)
    payout_type = models.CharField(max_length=40,
                                   choices=partner_constants.PRICINGTIER_TYPES)

    def __str__(self):
        return '{} - {}: {} | {}'.format(self.lower_bound,
                                       self.upper_bound,
                                       self.payout,
                                       self.pricing_tier_group)
