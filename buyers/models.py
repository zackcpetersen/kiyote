import pytz
from datetime import datetime, timedelta

from django.db import models
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
from mptt.models import TreeForeignKey

from accounts.mixins import UserChangeLogMixin
from buyers import constants as buyer_constants
from buyers.exceptions import BuyerGroupDuplicateLeadException, OfferDataRequiredException, \
    ValidProductRequiredException, AncestorInheritGeosException
from buyers.mixins import BuyerContractChannelMixin, BuyerContractFormMixin, \
    ContractSuppressionMixin, ContractGeosMixin, SisterBrandMixin
from contracts.mixins import ContractBillingIdMixin, ContractDeliveriesMixin, ContractVerticalMixin, \
    ContractWarmCallMixin, RevenueMethodMixin, RplMixin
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


@receiver(pre_save, sender='buyers.BuyerContract')
def check_buyer_inherit_geos(sender, instance, **kwargs):
    # Check if it's an existing Contract and if it's changing inherit_geos. If it is check ancestors
    # to see if any ancestors have inherit_geos set to False.
    saving_and_changing_inherit_geos = (instance.id and (instance.inherit_geos != BuyerContract.objects.get(
        id=instance.id).inherit_geos) and instance.inherit_geos)
    if saving_and_changing_inherit_geos:
        ancestors = instance.get_ancestors().filter(inherit_geos=False)
        if ancestors:
            raise AncestorInheritGeosException()
    # For Handling Creation of New Contracts
    elif instance.inherit_geos and instance.parent:
        parent_ancestors = instance.parent.get_ancestors(include_self=True).filter(inherit_geos=False)
        if parent_ancestors:
            raise AncestorInheritGeosException()


@receiver(pre_save, sender='buyers.OfferContract')
def check_offer_inherit_geos(sender, instance, **kwargs):
    # Same as check_buyer_inherit_geos method but for OfferContract
    saving_and_changing_inherit_geos = (instance.id and (instance.inherit_geos != OfferContract.objects.get(
        id=instance.id).inherit_geos) and instance.inherit_geos)
    if saving_and_changing_inherit_geos:
        ancestors = instance.parent.get_ancestors(include_self=True).filter(inherit_geos=False).exists()
        if ancestors:
            raise AncestorInheritGeosException()
    elif instance.inherit_geos:
        instance.parent.refresh_from_db()
        parent_ancestors = instance.parent.get_ancestors(include_self=True).filter(inherit_geos=False).exists()
        if parent_ancestors:
            raise AncestorInheritGeosException()


@receiver(post_save, sender='buyers.OfferContract')
def create_offer(sender, instance, **kwargs):
    if not hasattr(instance, 'offer'):
        product_id = instance.offer_data.get('product_id')
        if not product_id or not isinstance(product_id, int):
            raise OfferDataRequiredException(instance)
        product = Product.objects.get(pk=product_id)
        Offer.objects.create(name=instance.name, product=product, contract=instance)


pre_save.connect(sync_offer_offercontract, sender='buyers.OfferContract')
pre_save.connect(check_buyer_inherit_geos, sender='buyers.BuyerContract')
pre_save.connect(check_offer_inherit_geos, sender='buyers.OfferContract')
post_save.connect(create_offer, sender='buyers.OfferContract')


class BuyerGroup(TimestampMixin, DeletionProtectionMixin, UserChangeLogMixin, models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return 'BuyerGroup: {}'.format(self.name)


class BuyerContract(BuyerContractChannelMixin, ContractDeliveriesMixin, ContractWarmCallMixin,
                    BuyerContractFormMixin, ContractSuppressionMixin, ContractGeosMixin,
                    SisterBrandMixin, ContractVerticalMixin, RevenueMethodMixin,
                    ContractBillingIdMixin, RplMixin, Contract):
    buyer_group = models.ForeignKey(BuyerGroup, null=True, blank=True, on_delete=models.PROTECT)
    priority = models.IntegerField(
        default=buyer_constants.CONTRACT_PRIORITY_DEFAULT,
        choices=buyer_constants.CONTRACT_PRIORITY_CHOICES)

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
            ancestor_group = self.parent.get_ancestors(include_self=True).filter(buyer_group__isnull=False).first()
            if ancestor_group:
                return ancestor_group
        return self if self.buyer_group else None

    def is_vendable(self, data, postal_code, partner_contract, exit_on_exception=True):
        """
        Runs checks on a buyer contract to evaluate if it's vendable with the incoming form_data,
        if exit_on_exception is set to False it'll get a full list of all exceptions that cause the contract
        to not be vendable.

        :param data: (dict) The form data coming from search
        :param postal_code: (model instance) postal_code from the search
        :param partner_contract: (model instance) a partner_contract object
        :param exit_on_exception: (bool) whether to return all exceptions or exit on any exception

        :return: If the contract is vendable and/or exceptions
        """
        vendable_method_checks = [
            {
                'method': self.check_channels,
                'args': [partner_contract],
            },
            {
                'method': self.is_suppressed,
                'args': [partner_contract],
            },
            {
                'method': self.is_below_minimum_rpl,
                'args': [partner_contract, self.inherited_rpl],
            },
            {
                'method': self.is_capped,
                'args': None,
            },
            {
                'method': self.get_contract_relation_caps,
                'args': [partner_contract],
            },
            {
                'method': self.is_sister_brand,
                'args': [data],
            },
            {
                'method': self.check_leads_in_buyer_group,
                'args': [data.get('email')],
            },
            {
                'method': self.has_location,
                'args': [postal_code],
            },
            {
                'method': self.search_form_is_valid,
                'args': [data],
            },
        ]

        exceptions = []

        # Run through checks here
        for vendable in vendable_method_checks:
            arguments = vendable.get('args', [])
            if arguments:
                response, exception = vendable['method'](*arguments)
            else:
                response, exception = vendable['method']()

            if exception and exit_on_exception:
                # Return the most recent exception
                return False, exception
            else:
                exceptions.extend(exception)

        # This checks if exit_on_exception is set to False, we return vendability
        # with all the exceptions
        if not exit_on_exception and exceptions:
            return False, exceptions
        elif not exit_on_exception:
            return True, exceptions

        # If the function makes it here, the Contract was vendable
        return True, exceptions

    def get_contract_relation_caps(self, partner_contract):
        try:
            return self.contract_relations.get(
                partner_contract=partner_contract).is_capped()
        except models.ObjectDoesNotExist:
            return False, []

    def check_leads_in_buyer_group(self, email):
        #  returns queryset of leads matching a given email in the last x days
        #  in the BuyerGroup that BuyerContract belongs to
        parent_buyergroup_contract = self.get_buyer_group_ancestor_contract
        if parent_buyergroup_contract and parent_buyergroup_contract.buyer_group:
            matching_leads = Lead.objects.filter(
                data__lead_data__email=email,
                sold_at__gte=datetime.now(tz=pytz.UTC) - timedelta(
                    days=buyer_constants.BUYER_GROUP_DAYS),
                offer__contract__parent__in=parent_buyergroup_contract.buyer_group.buyercontract_set.exclude(
                    pk=self.pk).get_descendants(include_self=True))
            if matching_leads:
                return True, [BuyerGroupDuplicateLeadException(
                    parent_buyergroup_contract.buyer_group, self, email, matching_leads)]
            return False, []
        return False, []


class OfferContract(BuyerContractFormMixin, ContractSuppressionMixin, ContractGeosMixin,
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

    def is_vendable(self, data, postal_code, exit_on_exception=True):
        """
            Same as BuyerContract is_vendable method above ^
        """
        vendable_method_checks = [
            {
                'method': self.is_capped,
                'args': None,
            },
            {
                'method': self.is_sister_brand,
                'args': [data],
            },
            {
                'method': self.has_location,
                'args': [postal_code],
            },
            {
                'method': self.passing_form_score,
                'args': [data],
                'required': False,
            },
            {
                'method': self.search_form_is_valid,
                'args': [data],
            },
        ]

        exceptions = []

        for vendable in vendable_method_checks:
            arguments = vendable.get('args', [])
            required = vendable.get('required', True)
            if arguments:
                response, exception = vendable['method'](*arguments)
            else:
                response, exception = vendable['method']()

            if exception and exit_on_exception and required:
                return False, []
            else:
                exceptions.extend(exception)

        if not exit_on_exception and exceptions:
            return False, exceptions
        elif not exit_on_exception:
            return True, exceptions

        return True, exceptions


class Offer(TimestampMixin, DeletionProtectionMixin, UserChangeLogMixin, models.Model):
    name = models.CharField(max_length=255, verbose_name='Offer Name')
    contract = models.OneToOneField('buyers.OfferContract',
                                    on_delete=models.CASCADE)
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)

    def __str__(self):
        return 'Offer: {}'.format(self.name)


class Portal(TimestampMixin, UserChangeLogMixin):
    name = models.CharField(max_length=255)
    base_url = models.URLField(max_length=200)

    def __str__(self):
        return 'Portal: {}'.format(self.name)

    def url(self, offer_id):
        return self.base_url.format(offer_id=offer_id)
