import pytz
from datetime import datetime, timedelta
from django.db import models
from mptt.models import TreeForeignKey

from buyers import constants as buyer_constants
from buyers.exceptions import BuyerGroupDuplicateLeadException
from buyers.mixins import BuyerContractChannelMixin, ContractFormMixin, \
    ContractCapsMixin, ContractSuppressionMixin, ContractGeosMixin, \
    BuyerContractDeliveriesMixin
from contracts.models import Contract
from leads.models import Lead
from neutron.mixins import TimestampMixin


class BuyerGroup(TimestampMixin, models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return 'BuyerGroup: {}'.format(self.name)


class BuyerContract(BuyerContractChannelMixin, BuyerContractDeliveriesMixin,
                    ContractFormMixin, ContractCapsMixin,
                    ContractSuppressionMixin, ContractGeosMixin,
                    Contract):
    buyer_group = models.ForeignKey(BuyerGroup, null=True,
                                    blank=True, on_delete=models.PROTECT)
    revenue_method = models.ForeignKey('deliveries.BuyerDelivery', null=True,
                                       blank=True, on_delete=models.SET_NULL)
    channels = models.ManyToManyField('partners.Channel', blank=True)
    rpl = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)
    locations_hash = models.ForeignKey('locations.LocationSetHash',
                                       null=True, blank=True,
                                       on_delete=models.PROTECT)

    def __str__(self):
        return '{} ({})'.format(self.name, self.pk)

    @property
    def inherited_buyer_group(self):
        # Returns inherited CONTRACT that contains a buyer group
        return self.get_ancestors().filter(buyer_group__isnull=False).first()

    @property
    def descendant_buyer_groups(self):
        # Returns descendant CONTRACTS that contain a buyer group
        return self.get_descendants().filter(buyer_group__isnull=False)

    @property
    def descendants(self):
        return self.get_descendants().values_list('id', flat=True)

    @property
    def offers(self):
        return len(self.offer_set.all())

    @property
    def inherited_form(self):
        ancestors = self.get_ancestors(include_self=True)
        form_fields = []
        for ancestor in ancestors:
            if ancestor.form:
                form_fields.extend(ancestor.form.fields.all())
        return form_fields

    @property
    def fields(self):
        return self.inherited_form

    @property
    def get_bg_ancestor_contract(self):
        # Start at the top of MPTT tree and return 
        # first contract with a buyer group found
        if self.parent:
            return self.parent.get_ancestors(include_self=True).filter(buyer_group__isnull=False).first()
        return self if self.buyer_group else None

    def is_vendable(self, data, postal_code, partner_contract):
        is_suppressed, suppression_exceptions = self.is_suppressed(
            partner_contract, check_ancestors=False)
        bc_is_capped, bc_caps_exceptions = self.is_capped(
            check_ancestors=False)
        cr_is_capped, cr_caps_exceptions = self.get_contract_relation_caps(
            partner_contract)
        is_form_valid, forms_exceptions = self.search_form_is_valid(
            data, check_ancestors=False)
        has_location, geos_exceptions = self.has_location(
            postal_code, check_ancestors=False)
        buyer_group_dupe, buyer_group_exceptions = self.check_leads_in_buyer_group(
            data.get('email'))
        channel_allowed, channel_exceptions = self.check_channels(
            partner_contract)
        vendability = all([is_form_valid,
                           not is_suppressed,
                           not bc_is_capped,
                           not cr_is_capped,
                           not buyer_group_dupe,
                           has_location,
                           channel_allowed])
        exceptions = forms_exceptions + suppression_exceptions + \
            bc_caps_exceptions + cr_caps_exceptions + \
            geos_exceptions + buyer_group_exceptions + \
            channel_exceptions
        return vendability, exceptions

    def get_contract_relation_caps(self, partner_contract):
        try:
            return self.contract_relations.get(
                partner_contract=partner_contract).is_capped()
        except models.ObjectDoesNotExist:
            return False, []

    def save(self, *args, **kwargs):
        super(BuyerContract, self).save(*args, **kwargs)

    def check_leads_in_buyer_group(self, email):
        #  returns queryset of leads matching a given email in the last x days
        #  in the BuyerGroup that BuyerContract belongs to
        parent_bg_contract = self.get_bg_ancestor_contract
        if parent_bg_contract and parent_bg_contract.buyer_group:
            matching_leads = Lead.objects.filter(
                data__email=email,
                sold_at__gte=datetime.now(tz=pytz.UTC) - timedelta(
                    days=buyer_constants.BUYER_GROUP_DAYS),
                offer__contract__parent__in=self.buyer_group.buyercontract_set.exclude(
                    pk=self.pk).get_descendants(include_self=True))
            if matching_leads:
                return True, [BuyerGroupDuplicateLeadException(
                    parent_bg_contract.buyer_group, self, email, matching_leads)]
            return False, []
        return False, []


class OfferContract(ContractFormMixin, ContractCapsMixin,
                    ContractSuppressionMixin, ContractGeosMixin, Contract):
    parent = TreeForeignKey(BuyerContract, on_delete=models.CASCADE, null=True,
                            blank=True, related_name='offer_contracts')

    @property
    def inherited_form(self):
        ancestors = self.get_ancestors(include_self=True)
        form_fields = []
        for ancestor in ancestors:
            if ancestor.form:
                form_fields.extend(ancestor.form.fields.all())
        return form_fields

    def is_vendable(self, data, postal_code, partner_contract):
        is_suppressed, suppression_exceptions = self.is_suppressed(
            partner_contract, check_ancestors=False)
        oc_is_capped, oc_caps_exceptions = self.is_capped(
            check_ancestors=False)
        is_form_valid, forms_exceptions = self.search_form_is_valid(
            data, check_ancestors=False)
        has_location, geos_exceptions = self.has_location(
            postal_code, check_ancestors=False)
        vendability = all([is_form_valid,
                           not is_suppressed,
                           not oc_is_capped,
                           has_location])
        exceptions = forms_exceptions + suppression_exceptions + \
            oc_caps_exceptions + geos_exceptions
        return vendability, exceptions


class Offer(TimestampMixin, models.Model):
    name = models.CharField(max_length=255, verbose_name='Offer Name')
    contract = models.OneToOneField('buyers.OfferContract',
                                    on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)

    def __str__(self):
        return 'Offer: {}'.format(self.name)
