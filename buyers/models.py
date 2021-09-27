import pytz
from datetime import datetime, timedelta
from django.db import models
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
# This will need to be removed before v1 (see BuyerContract)
from mptt.managers import TreeManager
from mptt.models import TreeForeignKey

from buyers import constants as buyer_constants
from buyers.exceptions import BuyerGroupDuplicateLeadException, OfferDataRequiredException, \
    ValidProductRequiredException
from buyers.mixins import BuyerContractChannelMixin, BuyerContractFormMixin, \
    BuyerContractCapsMixin, ContractSuppressionMixin, ContractGeosMixin, \
    OfferContractCapsMixin, SisterBrandMixin, \
    MinimumRplMixin
from contracts.mixins import ContractDeliveriesMixin
from contracts.models import Contract
from leads.models import Lead
from neutron.mixins import DeletionProtectionMixin, TimestampMixin
from products.models.core_models import Product


@receiver(pre_save, sender='buyers.OfferContract')
def sync_offer_offercontract(sender, instance, **kwargs):
    if not instance.offer_data:
        raise OfferDataRequiredException(instance)
    product_id = instance.offer_data.get('product_id')
    if not product_id or not isinstance(product_id, int):
        raise OfferDataRequiredException(instance)
    product = Product.objects.filter(pk=product_id).first()
    if not product:
        raise ValidProductRequiredException(product_id)
    if hasattr(instance, 'offer') and instance.pk:
        instance_offer = instance.offer
        if instance_offer.name != instance.name:
            instance_offer.name = instance.name
        if product and not instance_offer.product or instance_offer.product != product:
            instance_offer.product = product
        instance_offer.save()


@receiver(post_save, sender='buyers.OfferContract')
def create_offer(sender, instance, **kwargs):
    if not hasattr(instance, 'offer'):
        product_id = instance.offer_data.get('product_id')
        if not product_id or not isinstance(product_id, int):
            raise OfferDataRequiredException(instance)
        product = Product.objects.get(pk=product_id)
        Offer.objects.create(name=instance.name, product=product, contract=instance)


pre_save.connect(sync_offer_offercontract, sender='buyers.OfferContract')
post_save.connect(create_offer, sender='buyers.OfferContract')


class BuyerGroup(TimestampMixin, DeletionProtectionMixin, models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return 'BuyerGroup: {}'.format(self.name)


class BuyerContract(BuyerContractChannelMixin, ContractDeliveriesMixin,
                    BuyerContractFormMixin, BuyerContractCapsMixin,
                    ContractSuppressionMixin, ContractGeosMixin,
                    SisterBrandMixin, MinimumRplMixin, Contract):
    buyer_group = models.ForeignKey(BuyerGroup, null=True,
                                    blank=True, on_delete=models.PROTECT)
    revenue_method = models.ForeignKey('deliveries.BuyerDelivery', null=True,
                                       blank=True, on_delete=models.SET_NULL)
    rpl = models.DecimalField(max_digits=20, decimal_places=2, default=0.00)
    priority = models.IntegerField(
        default=buyer_constants.CONTRACT_PRIORITY_DEFAULT,
        choices=buyer_constants.CONTRACT_PRIORITY_CHOICES)
    locations_hash = models.ForeignKey('locations.LocationSetHash',
                                       null=True, blank=True,
                                       on_delete=models.PROTECT)
    warm_call_transfer = models.BooleanField(default=False)

    # TODO: This will need to be removed before v1 (see BuyerContractChannelMixin)
    objects = TreeManager()

    @property
    def ancestor_buyer_group(self):
        # Returns ancestor CONTRACT that contains a buyer group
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
        return self.offer_contracts.count()

    @property
    def offer_url_template(self):
        if hasattr(self, 'offerurl'):
            return self.offerurl.full_offer_url
        return None

    @property
    def get_buyer_group_ancestor_contract(self):
        # Start at the top of MPTT tree and return 
        # first contract with a buyer group found
        if self.parent:
            return self.parent.get_ancestors(include_self=True).filter(buyer_group__isnull=False).first()
        return self if self.buyer_group else None

    def is_vendable(self, data, postal_code, partner_contract):
        is_suppressed, suppression_exceptions = self.is_suppressed(
            partner_contract, check_ancestors=False)
        buyer_contract_is_capped, buyer_contract_caps_exceptions = self.is_capped(
            check_ancestors=False)
        contract_relation_is_capped, contract_relation_caps_exceptions = self.get_contract_relation_caps(
            partner_contract)
        is_sister_brand, sister_brand_exceptions = self.is_sister_brand(data)
        is_below_minimum_rpl, minimum_rpl_exceptions = self.is_below_minimum_rpl(
            partner_contract, self.rpl)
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
                           not buyer_contract_is_capped,
                           not contract_relation_is_capped,
                           not is_sister_brand,
                           not is_below_minimum_rpl,
                           not buyer_group_dupe,
                           has_location,
                           channel_allowed])
        exceptions = forms_exceptions + suppression_exceptions + \
                     buyer_contract_caps_exceptions + contract_relation_caps_exceptions + \
                     sister_brand_exceptions + minimum_rpl_exceptions + geos_exceptions + buyer_group_exceptions + \
                     channel_exceptions
        return vendability, exceptions

    def get_contract_relation_caps(self, partner_contract):
        try:
            return self.contract_relations.get(
                partner_contract=partner_contract).is_capped()
        except models.ObjectDoesNotExist:
            return False, []

    def check_leads_in_buyer_group(self, email):
        #  returns queryset of leads matching a given email in the last x days
        #  in the BuyerGroup that BuyerContract belongs to
        parent_bg_contract = self.get_buyer_group_ancestor_contract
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


class OfferContract(BuyerContractFormMixin, OfferContractCapsMixin,
                    ContractSuppressionMixin, ContractGeosMixin,
                    SisterBrandMixin, Contract):
    parent = TreeForeignKey(BuyerContract,
                            on_delete=models.CASCADE,
                            related_name='offer_contracts')
    # product_id is currently REQUIRED in the offer_data - see OfferContract Signal above
    offer_data = models.JSONField(default=dict)
    priority = models.IntegerField(
        default=buyer_constants.CONTRACT_PRIORITY_DEFAULT,
        choices=buyer_constants.CONTRACT_PRIORITY_CHOICES)

    def __str__(self):
        return '{} - {}'.format(self.__class__.__name__, self.parent)

    def is_vendable(self, data, postal_code, partner_contract):
        is_suppressed, suppression_exceptions = self.is_suppressed(
            partner_contract, check_ancestors=False)
        is_capped, caps_exceptions = self.is_capped(
            check_ancestors=False)
        is_sister_brand, sister_brand_exceptions = self.is_sister_brand(data)
        is_form_valid, forms_exceptions = self.search_form_is_valid(
            data, check_ancestors=False)
        has_location, geos_exceptions = self.has_location(
            postal_code, check_ancestors=False)
        vendability = all([is_form_valid,
                           not is_suppressed,
                           not is_capped,
                           not is_sister_brand,
                           has_location])
        exceptions = forms_exceptions + suppression_exceptions + \
                     caps_exceptions + sister_brand_exceptions + geos_exceptions
        return vendability, exceptions


class Offer(TimestampMixin, DeletionProtectionMixin, models.Model):
    name = models.CharField(max_length=255, verbose_name='Offer Name')
    contract = models.OneToOneField('buyers.OfferContract',
                                    on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)

    def __str__(self):
        return 'Offer: {}'.format(self.name)


class OfferUrl(models.Model):
    buyer_contract = models.OneToOneField('buyers.BuyerContract',
                                          on_delete=models.CASCADE)
    website_url = models.CharField(help_text='Website for offer pages',
                                   max_length=255)
    offer_uri = models.CharField(
        help_text='Available parameters to pass: {offer_id}, {campaign_code}. '
                  'Ex: /offer/{offer_id}/?campaign_code={campaign_code}',
        max_length=255)

    @property
    def full_offer_url(self):
        return '{}{}'.format(self.website_url, self.offer_uri)


class Portal(TimestampMixin):
    name = models.CharField(max_length=255)
    base_url = models.URLField(max_length=200)

    def __str__(self):
        return 'Portal: {}'.format(self.name)

    def url(self, offer_id):
        return self.base_url.format(offer_id=offer_id)
