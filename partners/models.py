from django.db import models
from django.db.models import Q
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from contracts.models import Contract
from neutron import utils as neutron_utils
from neutron.mixins import TimestampMixin
from partners import constants as partners_constants
from partners.exceptions import PricingTierLowerBoundException, \
    UniquePricingTierException, PricingTierDoesNotExist
from partners.mixins import PartnerContractPingBackMixin, \
    PartnerContractSuppressionMixin, PartnerContractCapsMixin


@receiver(pre_save, sender='partners.PricingTier')
def check_unique_pricing_tier(sender, instance, **kwargs):
    lower = instance.lower_bound
    upper = instance.upper_bound
    if instance.pricing_tier_group.pricingtier_set.filter(
            Q(lower_bound__lte=lower, upper_bound__gte=lower)
            | Q(lower_bound__lte=upper, upper_bound__gte=upper)).exclude(pk=instance.pk):
        raise UniquePricingTierException(instance)

    if lower > upper:
        raise PricingTierLowerBoundException(instance)


pre_save.connect(check_unique_pricing_tier, sender='partners.PricingTier')


@receiver(pre_save, sender='partners.Campaign')
def generate_campaign_code(sender, instance, **kwargs):
    # generate prefix from first character of each word in contract name
    split_name = instance.contract.name.split()
    characters = [word[0] for word in split_name]
    code_prefix = ''.join(characters)[:3]
    # combine prefix with campaign_code
    campaign_code = neutron_utils.generate_random_value(
        partners_constants.CAMPAIGN_CODE_LENGTH)
    campaign_code_complete = '{}-{}'.format(code_prefix, campaign_code)
    # check if campaign code is unique & generate new one if not
    fail_unique_check = Campaign.objects.filter(code=campaign_code_complete)
    if fail_unique_check:
        return generate_campaign_code(sender, instance, **kwargs)
    instance.code = campaign_code_complete


pre_save.connect(generate_campaign_code, sender='partners.Campaign')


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
    minimum_rpl = models.DecimalField(max_digits=20, decimal_places=2,
                                      blank=True, null=True)

    def __str__(self):
        return '{} ({})'.format(self.name, self.pk)


class Campaign(TimestampMixin, models.Model):
    contract = models.ForeignKey(PartnerContract, on_delete=models.PROTECT)

    name = models.CharField(max_length=255, verbose_name='Campaign Name')
    code = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return 'Campaign {}'.format(self.name)

    @property
    def client(self):
        return self.contract.client.pk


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

    class Meta:
        constraints = [
            models.CheckConstraint(check=Q(lower_bound__gte=0),
                                   name='lower_bound_gte_0'),
            models.CheckConstraint(check=Q(upper_bound__gte=0),
                                   name='upper_bound_gte_0'),
        ]

    def __str__(self):
        return '{} - {}: {} | {}'.format(self.lower_bound,
                                         self.upper_bound,
                                         self.payout,
                                         self.pricing_tier_group)
