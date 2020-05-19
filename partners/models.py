from decimal import Decimal

from django.db import models
from django.db.models import Q
from django.db.models.signals import pre_save
from django.dispatch import receiver

from contracts.models import Contract
from partners import constants as partner_constants
from partners.exceptions import PricingTierDoesNotExist, PricingTierLowerBoundException, \
    UniquePricingTierException
from partners.mixins import PartnerContractPingBackMixin, PartnerContractSuppressionMixin, \
    PartnerContractCapsMixin


@receiver(pre_save, sender='partners.PricingTier')
def check_unique_pricing_tier(sender, instance, **kwargs):
    lower = instance.lower_bound
    upper = instance.upper_bound
    if instance.pricing_tier_group.pricingtier_set.filter(
            Q(lower_bound__lte=lower, upper_bound__gte=lower)
            | Q(lower_bound__lte=upper, upper_bound__gte=upper)):
        raise UniquePricingTierException(instance)

    if lower > upper:
        raise PricingTierLowerBoundException(instance)


pre_save.connect(check_unique_pricing_tier, sender='partners.PricingTier')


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


class Campaign(models.Model):
    contract = models.ForeignKey(PartnerContract, on_delete=models.PROTECT)

    name = models.CharField(max_length=255, verbose_name='Campaign Name')
    code = models.CharField(max_length=255, verbose_name='Campaign Code')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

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
                                   choices=partner_constants.PRICINGTIER_TYPES,
                                   default=partner_constants.PRICINGTIER_ABSOLUTE)

    class Meta:
        constraints = [
            models.CheckConstraint(check=models.Q(lower_bound__gte=0),
                                   name='lower_bound_gte_0'),
            models.CheckConstraint(check=models.Q(upper_bound__gte=0),
                                   name='upper_bound_gte_0'),
        ]

    def __str__(self):
        return '{} - {}: {} | {}'.format(self.lower_bound,
                                         self.upper_bound,
                                         self.payout,
                                         self.pricing_tier_group)
