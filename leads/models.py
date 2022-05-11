from decimal import Decimal
import re

from django.db import models
from django.db.models.signals import pre_save
from django.dispatch import receiver
from django import forms as django_forms

from accounts.mixins import UserChangeLogMixin
from deliveries.models import BuyerDelivery, IntegrationDelivery
from leads import constants as leads_constants
from leads import exceptions as leads_exceptions
from neutron.mixins import TimestampMixin, DeletionProtectionMixin
from search.models import ParentSearch


@receiver(pre_save, sender='leads.Lead')
def recalculate_revenue(sender, instance, **kwargs):
    if instance.pk:
        old_revenue = sender.objects.get(pk=instance.pk).revenue
        if not old_revenue == instance.revenue:
            instance.calculate_rev_margin_payout(save=False)


@receiver(pre_save, sender='leads.Lead')
def sold_rejected_or_returned(sender, instance, **kwargs):
    if instance.pk:
        old_lead = sender.objects.get(pk=instance.pk)

        returned_field_set = bool(old_lead.returned_at != instance.returned_at)
        sold_field_set = bool(old_lead.sold_at != instance.sold_at)
        rejected_field_set = bool(old_lead.rejected_at != instance.rejected_at)

        if sum([returned_field_set, sold_field_set, rejected_field_set]) >= 2:
            raise leads_exceptions.MultipleDateSet()

        if returned_field_set:
            instance.revenue = 0
            instance.calculate_rev_margin_payout(save=False)
            instance.sold_at = None
            instance.rejected_at = None
        elif sold_field_set:
            instance.reason = None
            instance.revenue = instance.get_revenue()
            instance.calculate_rev_margin_payout(save=False)
            instance.rejected_at = None
            instance.returned_at = None
        elif rejected_field_set:
            instance.sold_at = None
            instance.returned_at = None
    elif sum([bool(instance.sold_at), bool(instance.returned_at), bool(instance.rejected_at)]) >= 2:
        raise leads_exceptions.MultipleDateSet()


@receiver(pre_save, sender='leads.Lead')
def lead_reattribute_payout(sender, instance, **kwargs):
    if instance.pk:
        original = sender.objects.get(id=instance.pk)
        if original.offer != instance.offer or original.api_contract != instance.api_contract:
            revenue = instance.get_revenue()
            instance.revenue = revenue
            instance.calculate_rev_margin_payout(save=False)
        elif original.campaign != instance.campaign:
            instance.calculate_rev_margin_payout(save=False)


pre_save.connect(recalculate_revenue, sender='leads.Lead')
pre_save.connect(sold_rejected_or_returned, sender='leads.Lead')
pre_save.connect(lead_reattribute_payout, sender='leads.Lead')


class Lead(DeletionProtectionMixin, models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sold_at = models.DateTimeField(blank=True, null=True)
    rejected_at = models.DateTimeField(blank=True, null=True)
    returned_at = models.DateTimeField(blank=True, null=True)

    margin = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal(0.0))
    payout = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal(0.0))
    revenue = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal(0.0))

    data = models.JSONField(default=dict)

    campaign = models.ForeignKey(
        'partners.Campaign', blank=True, null=True,
        on_delete=models.PROTECT)

    offer = models.ForeignKey(
        'buyers.Offer', blank=True, null=True, on_delete=models.PROTECT)

    api_contract = models.ForeignKey(
        'integrations.ApiIntegrationContract',
        blank=True, null=True, on_delete=models.PROTECT)

    reason = models.ForeignKey(
        'leads.Reason', blank=True, null=True, on_delete=models.PROTECT)

    def __str__(self):
        return "Lead {} {}".format(
            self.pk, self.data.get(
                'email', '{} {}'.format(
                    self.data.get('first_name'),
                    self.data.get('last_name'))))

    def successful_historic_delivery(self, contract_class_name, ancestor_delivery,
                                     status=leads_constants.TRANSACTION_STATUS_SUCCESS):
        """
        Check if delivery has an associated successful DeliveryTransaction

        contract_class_name should be BuyerContract or ApiIntegrationContract
        """
        delivery_filter = models.Q(
            buyer_delivery=ancestor_delivery) if contract_class_name == 'BuyerContract' \
            else models.Q(integration_delivery=ancestor_delivery)

        return DeliveryTransaction.objects.filter(delivery_filter, status=status, lead=self).exists()

    @property
    def active_uuid(self):
        # return most recently created group_uuid associated to lead
        return self.transaction_set.order_by('created_at').last().group_uuid

    @property
    def all_uuids(self):
        return self.transaction_set.values_list('group_uuid', flat=True).distinct('group_uuid')

    def get_revenue_method_contract(self):
        if self.offer and self.api_contract:
            raise AttributeError('Lead cannot have both ApiIntegrationContract and Offer')
        if self.offer:
            return self.offer.contract.parent
        return self.api_contract

    def convert_to_dict(self, *args):
        """
        Takes any number of django_forms (args), converts them into dictionaries and returns a combined dict
        """
        combined_fields = {}
        for form in args:
            if isinstance(form, django_forms.Form):
                for key, val in form.fields.items():
                    initial = val.initial
                    value = initial[0] if (isinstance(initial, list) and len(initial) == 1) else initial
                    combined_fields.update({key: value})

        return combined_fields

    def get_deliveries(self, submitting_contract, delivery_contract, lead):
        lead_data = self.data.get('submit_data', {})
        if self.offer:
            main_contract_fields = submitting_contract.form.generate_delivery_data(lead_data)
            contract_hidden_fields = submitting_contract.form.generate_hidden_fields()
            injected_field_data = submitting_contract.form.generate_injected_fields(lead)

            combined_form_data = self.convert_to_dict(main_contract_fields, contract_hidden_fields)
            lead_data = {**lead_data, **combined_form_data, **injected_field_data}
        return delivery_contract.attempt_deliveries(lead_data)

    @property
    def lead_data(self):
        return self.data.get('lead_data') or self.data

    # With larger querysets, select_related is very helpful for these properties
    @property
    def integration_client(self):
        if self.api_contract:
            return self.api_contract.client

    @property
    def integration_contract(self):
        if self.api_contract:
            return self.api_contract

    @property
    def buyer_client(self):
        if self.offer:
            return self.offer.contract.parent.client

    @property
    def buyer_contract(self):
        if self.offer:
            return self.offer.contract.parent

    @property
    def offer_contract(self):
        if self.offer:
            return self.offer.contract

    @property
    def brand(self):
        if self.offer:
            return self.offer.product.product_group.brand

    @property
    def partner_client(self):
        if self.campaign:
            return self.campaign.contract.client

    @property
    def partner_contract(self):
        if self.campaign:
            return self.campaign.contract

    @property
    def product_group(self):
        if self.offer:
            return self.offer.product.product_group

    def get_revenue(self):
        """
        Internal Offer should look for RPL (in self or ancestors)
        External offer should look for RPL, then try to find an payout in search if RPL doesn't exist
        """
        if self.offer:
            # internal submit - get RPL
            for contract in self.offer.contract.parent.get_ancestors(
                    include_self=True, ascending=True):
                return contract.inherited_rpl

        # external submit - grab from integration_search.data
        parent_search = self.data.get('parent_search')
        offer_hash = self.data.get('offer_hash')
        if self.api_contract:
            if self.api_contract.rpl:
                return self.api_contract.rpl
            if parent_search and offer_hash:
                external_searches = ParentSearch.objects.get(
                    pk=parent_search.get('id')).integration_searches.filter(data__icontains=offer_hash)
                external_search = external_searches.first()
                if external_search:
                    return external_search.get_payout(offer_hash)

        return Decimal(0.00)

    def calculate_payout(self):
        pricing_tier = self.get_custom_pricing_tier()
        if pricing_tier:
            return pricing_tier.payout
        pricing_tier_ancestor = self.campaign.contract.get_ancestors(
            include_self=True, ascending=True).filter(pricing_tier_group__isnull=False).first()
        if pricing_tier_ancestor:
            tier = pricing_tier_ancestor.pricing_tier_group.get_applicable_tier(self.revenue)
            return tier.payout
        return Decimal(0.0)

    def calculate_margin(self):
        return self.revenue - self.payout

    def get_custom_pricing_tier(self):
        if self.offer:
            contract_with_relation = self.campaign.contract.get_ancestors(
                include_self=True, ascending=True).filter(contract_relations__isnull=False).first()
            if contract_with_relation:
                relation = contract_with_relation.contract_relations.filter(
                    buyer_contract=self.offer.contract.parent).first()
                if relation and relation.pricing_tier_group:
                    return relation.pricing_tier_group.get_applicable_tier(self.revenue)
        return None

    def calculate_rev_margin_payout(self, save=True):
        self.payout = self.calculate_payout()
        self.margin = self.calculate_margin()
        if save:
            self.save()

    def check_test_email(self):
        lead_data = self.data.get('lead_data')
        if lead_data and lead_data.get('email'):
            if any(test_email in lead_data.get('email') for test_email in leads_constants.TEST_EMAIL_STRINGS):
                return True, leads_exceptions.LeadEmailIsTestException(lead_data.get('email'))
        return False, []


class Transaction(models.Model):
    type = models.CharField(max_length=1020, choices=leads_constants.TRANSACTION_TYPE_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    group_uuid = models.CharField(max_length=36, editable=False)
    status = models.CharField(
        max_length=40, choices=leads_constants.TRANSACTION_STATUS_CHOICES)

    lead = models.ForeignKey(Lead, null=True, blank=True,
                             on_delete=models.PROTECT)

    @property
    def get_type_transaction(self):
        if hasattr(self, 'channeltransaction'):
            return self.channeltransaction
        elif hasattr(self, 'duplicatetransaction'):
            return self.duplicatetransaction
        elif hasattr(self, 'geotransaction'):
            return self.geotransaction
        elif hasattr(self, 'formtransaction'):
            return self.formtransaction
        elif hasattr(self, 'captransaction'):
            return self.captransaction
        elif hasattr(self, 'suppressiontransaction'):
            return self.suppressiontransaction
        elif hasattr(self, 'buyergrouptransaction'):
            return self.buyergrouptransaction
        elif hasattr(self, 'pingbacktransaction'):
            return self.pingbacktransaction
        elif hasattr(self, 'deliverytransaction'):
            return self.deliverytransaction
        elif hasattr(self, 'revenuetransaction'):
            return self.revenuetransaction
        elif hasattr(self, 'testemailtransaction'):
            return self.testemailtransaction
        elif hasattr(self, 'scoringtransaction'):
            return self.scoringtransaction
        return None


class TestEmailTransaction(Transaction):
    response = models.TextField(null=True, blank=True)


class ChannelTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)


class DuplicateTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)


class GeoTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)


class FormTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)


class CapTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)


class SuppressionTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)


class BuyerGroupTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)


class PingBackTransaction(Transaction):
    request = models.JSONField(null=True, blank=True)
    response = models.JSONField(null=True, blank=True)
    ping_back_url = models.URLField(null=True, blank=True)


class DeliveryTransaction(Transaction):
    request = models.JSONField(null=True, blank=True)
    response = models.JSONField(null=True, blank=True)
    buyer_delivery = models.ForeignKey(BuyerDelivery, on_delete=models.SET_NULL, blank=True, null=True)
    integration_delivery = models.ForeignKey(IntegrationDelivery, on_delete=models.SET_NULL, blank=True, null=True)
    message = models.CharField(max_length=2054, blank=True, null=True)

    @property
    def mapping_id(self):
        if self.lead.reason:
            if self.lead.reason.reasonmapping_set.exists():
                return self.lead.reason.reasonmapping_set.last().pk


class RevenueTransaction(Transaction):
    response = models.JSONField(null=True, blank=True)
    revenue = models.PositiveSmallIntegerField(blank=True, null=True)
    payout = models.PositiveSmallIntegerField(blank=True, null=True)
    margin = models.PositiveSmallIntegerField(blank=True, null=True)


class ScoringTransaction(Transaction):
    score = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    offer_contract = models.ForeignKey('buyers.OfferContract',
                                       blank=True, null=True,
                                       on_delete=models.SET_NULL)


class ReasonMapping(DeletionProtectionMixin, models.Model):
    reason = models.ForeignKey('leads.Reason', on_delete=models.PROTECT)
    base_delivery = models.ForeignKey('deliveries.BaseDelivery', on_delete=models.PROTECT)

    def __str__(self):
        return '{} - BaseDelivery: {}'.format(self.reason.name, self.base_delivery.pk)

    @property
    def combined_regex(self):
        if self.regex_pieces.exists():
            regex_builder = ''
            for piece in self.regex_pieces.all().order_by('order'):
                escaped_value = re.escape(piece.regex_pattern)
                regex_builder += piece.regex_type.format(escaped_value)
            return regex_builder
        return None

    def get_reason(self, response):
        if self.combined_regex:
            escaped_response = str(response)
            match = re.search(self.combined_regex, escaped_response)
            if match:
                return self.reason, match.group()
        return None, ()

    def historic_deliveries(self):
        # does this need to be filtered further? currently checking all leads without a reason
        for delivery in DeliveryTransaction.objects.filter(
                lead__reason__isnull=True,
                response__isnull=False,
                lead__sold_at__isnull=True).order_by('-created_at'):
            reason, regex_match = self.get_reason(delivery.response)
            if reason:
                lead = delivery.lead
                lead.reason = reason
                lead.save()


class Reason(DeletionProtectionMixin, models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class RegexPiece(models.Model):
    regex_type = models.CharField(choices=leads_constants.REGEX_GENERATOR_VALUES, max_length=255)
    regex_pattern = models.CharField(max_length=255)
    reason_mapping = models.ForeignKey('leads.ReasonMapping', on_delete=models.CASCADE, related_name="regex_pieces")
    order = models.IntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['reason_mapping', 'order'], name='unique_reason_ordering')
        ]
        ordering = ['order']

    def __str__(self):
        return '{} - {}'.format(self.regex_type, self.regex_pattern)


class LeadRequest(models.Model):
    lead = models.OneToOneField(Lead, on_delete=models.CASCADE,
                                related_name='request')
    data = models.JSONField(default=dict)
    headers = models.JSONField(default=dict)
    # TODO some middleware is preventing me from saving request.body.decode() - could remove this altogether
    raw = models.CharField(max_length=10000, blank=True, null=True)


class LeadComment(TimestampMixin, UserChangeLogMixin, models.Model):
    description = models.TextField()
    lead = models.ForeignKey('leads.Lead', on_delete=models.CASCADE, related_name='comments')
    created_by = models.ForeignKey('accounts.User', on_delete=models.CASCADE)
