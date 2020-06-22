from decimal import Decimal
import re

from django.contrib.postgres.fields import JSONField
from django.db import models

from leads import constants as leads_constants


class Lead(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sold_at = models.DateTimeField(null=True)

    margin = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    payout = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)
    revenue = models.DecimalField(max_digits=20, decimal_places=2, default=0.0)

    data = JSONField(null=True)

    campaign = models.ForeignKey(
        'partners.Campaign', default=None, blank=True, null=True,
        on_delete=models.PROTECT)

    offer = models.ForeignKey(
        'buyers.Offer', null=True, blank=True, on_delete=models.PROTECT)

    def __str__(self):
        return "Lead {} {}".format(
            self.pk, self.data.get('email',
                                   '{} {}'.format(self.data.get('first_name'),
                                                  self.data.get('last_name')
                                                  )))

    def get_revenue(self):
        for contract in self.offer.contract.get_ancestors(
                include_self=True, ascending=True):
            if contract.rpl:
                return contract.rpl

    def calculate_payout(self):
        pricing_tier = self.get_custom_pricing_tier()
        if pricing_tier:
            return pricing_tier.payout
        elif self.campaign.contract.pricing_tier_group:
            tier = self.campaign.contract.pricing_tier_group.get_applicable_tier(self.revenue)
            return tier.payout
        return Decimal(0.0)

    def calculate_margin(self):
        return self.revenue - self.payout

    def get_custom_pricing_tier(self):
        relation_manager = self.campaign.contract.buyer_contract_relation
        if relation_manager.filter(buyer_contract=self.offer.contract):
            contract_relation = relation_manager.get(buyer_contract=self.offer.contract)
            if contract_relation.pricing_tier_group:
                return contract_relation.pricing_tier_group.get_applicable_tier(self.revenue)
            return None
        return None

    def calculate_rev_margin_payout(self):
        self.revenue = self.get_revenue()
        self.payout = self.calculate_payout()
        self.margin = self.calculate_margin()
        self.save()


class Transaction(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    group_uuid = models.CharField(max_length=36, editable=False)

    status = models.CharField(
        max_length=40, choices=leads_constants.TRANSACTION_STATUS_CHOICES)

    lead = models.ForeignKey(Lead, null=True, blank=True,
                             on_delete=models.PROTECT)


class ChannelTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class DuplicateTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class GeoTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class FormTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class CapTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class SuppressionTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class BuyerGroupTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class PingBackTransaction(Transaction):
    request = models.TextField(null=True, blank=True)
    response = models.TextField(null=True, blank=True)
    ping_back_url = models.URLField(null=True, blank=True)


class DeliveryTransaction(Transaction):
    request = models.TextField(null=True, blank=True)
    response = models.TextField(null=True, blank=True)


class RevenueTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class TransactionReasonMapping(models.Model):
    reason = models.ForeignKey('leads.Reason', on_delete=models.PROTECT)
    delivery = models.ForeignKey('leads.DeliveryTransaction', on_delete=models.PROTECT)
    regex = models.ForeignKey('leads.RegexPieces', on_delete=models.PROTECT)

    def get_reason(self, reason, delivery):
        reason_mappings = self.objects.filter(reason=reason, delivery=delivery)
        for mapping in reason_mappings:
            match = re.search(mapping.regex.regex_value, reason)
            if match:
                return mapping.reason, match.groups()
            return None, ()
        return None, ()

    def get_or_create_reason_mapping(self, reason, delivery, regex):
        mapping = self.objects.get(reason=reason, delivery=delivery, regex=regex)
        return mapping if mapping else self.objects.create(
            reason=reason, delivery=delivery, regex=regex
        )


class Reason(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()
    # parent_reason = models.ForeignKey('deliveries.Reason', blank=True, null=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ('name',)


class RegexPieces(models.Model):
    regex_type = models.CharField(choices=leads_constants.REGEX_GENERATOR_TYPES, max_length=255)
    regex_value = models.CharField(choices=leads_constants.REGEX_GENERATOR_VALUES, max_length=255)

    def __str__(self):
        return self.regex_type
