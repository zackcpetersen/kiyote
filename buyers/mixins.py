import json

from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models.signals import m2m_changed, post_save, pre_save
from django.dispatch import receiver

from buyers import exceptions as buyer_exceptions
from contracts import exceptions as contract_exceptions
from forms.models import BooleanField, Form, HiddenField, OptionField, TextField
from geos import constants as geos_constants
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from geos.exceptions import GeoLocationNotFoundException
from geos.models import Geo
# from geos.tasks import update_elastic_cache
from leads.models import Lead
from locations.models import Location
from partners.models import Channel


# TODO come back to this when we fix elastic
# def update_elastic_geos(instance, **kwargs):
#     geo = instance
#     # TODO can't get .delay to work because the ELASTIC_SEARCH_URL isn't connecting properly from celery
#     # update_elastic_cache.delay(geo.pk)
#     update_elastic_cache(geo.pk)


def check_buyer_contract_field_duplicate(instance, field_type):
    family = instance.form.buyercontract.get_family()
    duplicate_field = field_type.objects.filter(
        base_field=instance.base_field,
        form__buyercontract__in=family
    ).exclude(pk=instance.pk)
    if duplicate_field.exists():
        raise contract_exceptions.ContractDuplicateFieldException(
            instance.form.buyercontract,
            duplicate_field.first().form.buyercontract,
            duplicate_field.first().base_field.name)


def check_offer_contract_field_duplicate(instance, field_type):
    family = instance.form.offercontract.get_family()
    duplicate_field = field_type.objects.filter(
        base_field=instance.base_field,
        form__offercontract__in=family
    ).exclude(pk=instance.pk)
    if duplicate_field.exists():
        raise contract_exceptions.ContractDuplicateFieldException(
            instance.form.offercontract,
            duplicate_field.first().form.offercontract,
            duplicate_field.first().base_field.name)


@receiver(pre_save, sender=BooleanField)
def check_duplicate_boolean_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        if hasattr(instance.form, 'buyercontract'):
            check_buyer_contract_field_duplicate(instance, BooleanField)
        elif hasattr(instance.form, 'offercontract'):
            check_offer_contract_field_duplicate(instance, BooleanField)


@receiver(pre_save, sender=OptionField)
def check_duplicate_option_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        if hasattr(instance.form, 'buyercontract'):
            check_buyer_contract_field_duplicate(instance, OptionField)
        elif hasattr(instance.form, 'offercontract'):
            check_offer_contract_field_duplicate(instance, OptionField)


@receiver(pre_save, sender=TextField)
def check_duplicate_text_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        if hasattr(instance.form, 'buyercontract'):
            check_buyer_contract_field_duplicate(instance, TextField)
        elif hasattr(instance.form, 'offercontract'):
            check_offer_contract_field_duplicate(instance, TextField)


@receiver(pre_save, sender=HiddenField)
def check_duplicate_hidden_field(sender, instance, **kwargs):
    if hasattr(instance, 'form') and instance.base_field:
        if hasattr(instance.form, 'buyercontract'):
            check_buyer_contract_field_duplicate(instance, HiddenField)
        elif hasattr(instance.form, 'offercontract'):
            check_offer_contract_field_duplicate(instance, HiddenField)


@receiver(pre_save, sender=Geo)
def check_contract_family_locations(sender, instance, **kwargs):
    # need to check for instance buyer_contract due to issue with running db fixtures
    if instance.pk and hasattr(instance, 'buyercontract'):
        contract_with_locations = instance.buyercontract.get_family().filter(
            geo__locations__isnull=False).exclude(
            pk=instance.buyercontract.pk).distinct()
        if contract_with_locations:
            raise buyer_exceptions.ContractGeoNotAllowedException(
                contract_with_locations, instance)


@receiver(pre_save, sender='buyers.BuyerContract')
def check_buyer_contract_family_channels(sender, instance, **kwargs):
    if instance.pk and hasattr(instance, 'channel'):
        contract_with_channels = instance.get_family().filter(
            channels__isnull=False).exclude(pk=instance.pk).distinct()
        if contract_with_channels:
            raise buyer_exceptions.BuyerChannelNotAllowedException(
                contract_with_channels, instance)


@receiver(pre_save, sender='buyers.BuyerContract')
def check_ancestor_buyer_group(sender, instance, **kwargs):
    if instance.buyer_group:
        ancestor = instance.get_buyer_group_ancestor_contract
        if ancestor and ancestor != instance:
            raise buyer_exceptions.NoChildBuyerGroupAllowedException(ancestor)


@receiver(post_save, sender='buyers.BuyerContract')
def remove_descendant_buyer_groups(sender, instance, **kwargs):
    if instance.buyer_group:
        descendants = instance.get_descendants().filter(buyer_group__isnull=False)
        descendants.update(buyer_group=None)



pre_save.connect(check_duplicate_option_field, sender=OptionField)
pre_save.connect(check_duplicate_text_field, sender=TextField)
pre_save.connect(check_duplicate_boolean_field, sender=BooleanField)
pre_save.connect(check_duplicate_hidden_field, sender=HiddenField)
pre_save.connect(check_contract_family_locations, sender=Geo)
pre_save.connect(check_buyer_contract_family_channels, sender='buyers.BuyerContract')
pre_save.connect(check_ancestor_buyer_group, sender='buyers.BuyerContract')
post_save.connect(remove_descendant_buyer_groups, sender='buyers.BuyerContract')


# TODO come back to this when we fix elastic
# m2m_changed.connect(update_elastic_geos, sender=Geo.locations.through)


class BuyerContractFormMixin(models.Model):
    form = models.OneToOneField(Form, null=True, blank=True,
                                on_delete=models.SET_NULL)
    minimum_score = models.PositiveSmallIntegerField(
        default=0, validators=[MaxValueValidator(100)],
        help_text='Select a value between 0-100')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.form is None:
            self.form = Form.objects.create()
        super(BuyerContractFormMixin, self).save(*args, **kwargs)
        self.check_minimum_score()

    def check_minimum_score(self):
        # If a contract does not have option fields with weight and options with scores it cannot have a minimum score
        if hasattr(self, 'minimum_score') and self.minimum_score:
            weighted_option_fields_with_scores = self.inherited_fields.filter(
                optionfield__isnull=False, optionfield__weight__gt=0, optionfield__options__score__gt=0)
            if not weighted_option_fields_with_scores.exists():
                self.minimum_score = 0
                self.save()
                raise buyer_exceptions.MinimumScoreException(self)

    @property
    def inherited_minimum_score(self):
        contract, class_name = self.get_contract_type()
        if not (class_name == 'OfferContract' and self.minimum_score):
            lowest_contract_with_score = contract.get_ancestors(
                ascending=True, include_self=True).filter(minimum_score__gt=0).first()
            if lowest_contract_with_score:
                return lowest_contract_with_score.minimum_score
        return self.minimum_score

    @staticmethod
    def handle_single_vs_multi_select_field(option_field, user_options):
        if option_field.multi_select:
            traversal = models.Q(base_option__value__in=user_options)
        else:
            traversal = models.Q(base_option__value=user_options)
        return sum(option_field.options.filter(traversal).values_list('score', flat=True))

    def passing_form_score(self, data):
        if self.inherited_minimum_score:
            option_fields = self.form.get_inherited_fields.filter(
                optionfield__isnull=False,
                optionfield__weight__gt=0,
                optionfield__options__isnull=False,
                optionfield__base_field__name__in=data.keys()
            ).distinct()
            form_score = 0
            for field in option_fields:
                option_field = field.optionfield
                base_field_name = option_field.base_field_name
                try:
                    user_options = json.loads(data.get(base_field_name))
                except (json.JSONDecodeError, TypeError):
                    user_options = data.get(base_field_name)
                if user_options and isinstance(user_options, list):
                    field_score = self.handle_single_vs_multi_select_field(option_field, user_options)
                    form_score += (option_field.weight * field_score)

            if form_score < self.inherited_minimum_score:
                return False, [buyer_exceptions.FormScoreException(form_score, self.minimum_score)]
        return True, []

    def search_form_is_valid(self, data, check_ancestors=True):
        if check_ancestors:
            vendability = []
            exceptions = []
            the_ansc = [ancestor.search_form_is_valid(data, False)
                        for ancestor in
                        self.get_ancestors(ascending=True, include_self=True)]
            for is_vendable, exceptions in the_ansc:
                vendability.append(is_vendable)
                exceptions.extend(exceptions)

            return all(vendability), exceptions

        if self.form:
            form = self.form.generate_search_form(data)
            if form.is_valid():
                return True, []
            else:
                return False, [buyer_exceptions.ContractFormException(
                    self, form.errors)]
        else:
            return True, []

    def scrub_form_is_valid(self, data, check_ancestors=True):
        if check_ancestors:
            vendability = []
            exceptions = []

            is_vendable, exceptions_list = self.scrub_form_is_valid(data, False)
            vendability.append(is_vendable)
            exceptions.append(exceptions_list)

            the_ansc = [ancestor.scrub_form_is_valid(data, False)
                        for ancestor in self.parent.get_ancestors(
                    ascending=True, include_self=True)]
            for is_vendable, exceptions in the_ansc:
                vendability.append(is_vendable)
                exceptions.extend(exceptions)

            return all(vendability), [exceptions]

        if self.form:
            form = self.form.generate_scrub_form(data)
            if form.is_valid():
                return True, []
            else:
                return False, [buyer_exceptions.ContractFormException(
                    self, form.errors)]
        else:
            return True, []


class ContractSuppressionMixin:
    def is_suppressed(self, partner_contract, check_ancestors=True,
                      lead_stage=False):
        if check_ancestors:
            vendability = []
            exceptions = []
            if lead_stage:
                is_vendable, exceptions_list = self.is_suppressed(
                    partner_contract, False)
                vendability.append(is_vendable)
                exceptions.extend(exceptions_list)

                self.check_suppressions_ancestors(partner_contract, self.parent,
                                                  vendability, exceptions)
                return any(vendability), exceptions
            else:
                self.check_suppressions_ancestors(partner_contract, self,
                                                  vendability, exceptions)
                return any(vendability), exceptions

        if hasattr(self, 'contract_relations'):
            if self.contract_relations.filter(partner_contract=partner_contract,
                                              suppressed=True).exists():
                return True, [buyer_exceptions.ContractIsSuppressedException(
                    self, partner_contract)]
        return False, []

    @staticmethod
    def check_suppressions_ancestors(partner_contract, contract, vendability,
                                     exceptions):
        the_ansc = [ancestor.is_suppressed(
            partner_contract, check_ancestors=False) for ancestor in
            contract.get_ancestors(
                ascending=True, include_self=True)]
        for is_vendable, contract_exceptions in the_ansc:
            vendability.append(is_vendable)
            exceptions.extend(contract_exceptions)


class ContractGeosMixin(models.Model):
    geo = models.OneToOneField(Geo, null=True, blank=True,
                               on_delete=models.SET_NULL)
    inherit_geos = models.BooleanField(default=True)
    locations_hash = models.ForeignKey('locations.LocationSetHash',
                                       null=True, blank=True,
                                       on_delete=models.PROTECT)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        # Cannot check for `if not self.geo` - see geo model __bool__ method for details
        if self.geo is None:
            self.geo = Geo.objects.create()
        super(ContractGeosMixin, self).save(*args, **kwargs)

    def get_locations(self, class_name, location_pks):
        locations = Location.objects.filter(pk__in=location_pks).annotate(
            contract_id=models.F('geo__buyercontract__id'),
            contract_name=models.F('geo__buyercontract__name'))

        if class_name == 'OfferContract':
            locations |= self.geo.locations.annotate(
                contract_id=models.F('geo__offercontract__id'),
                contract_name=models.F('geo__offercontract__name'))
        return locations

    @property
    def family_locations(self):
        """
        Check in case a parent contract DOES NOT include a location that a descendant contract does,
        Descendant contract should still be vendable
        """
        if self.inherit_geos:
            # Not calling get_family() because descendants need OfferContract
            # locations too, see descendant_locations for more
            locations = self.inherited_locations
            locations |= self.descendant_locations
            return locations
        # DO NOT inherit geos, only return descendant locations
        return self.descendant_locations

    @property
    def descendant_locations(self):
        """
        Return all descendant locations, including those found in offer contracts, buyer contracts, and self
        """
        contract, class_name = self.get_contract_type()
        if class_name == 'OfferContract':
            # Offer contracts do not have descendants, return self.geo.locations
            location_pks = self.geo.locations.values_list('pk', flat=True)
            return self.get_locations(class_name, location_pks)

        descendant_contracts = contract.get_descendants(include_self=True)
        # Add buyer contract descendant location pks
        location_pks = descendant_contracts.filter(
            geo__locations__isnull=False).values_list('geo__locations__pk', flat=True)
        locations = self.get_locations(class_name, location_pks)

        # Add descendant offer contract location pks too
        buyers_with_descendant_offer_contracts = descendant_contracts.filter(
            offer_contracts__isnull=False)
        if buyers_with_descendant_offer_contracts.exists():
            offer_contract_locations = buyers_with_descendant_offer_contracts.values_list(
                'offer_contracts__geo__locations__pk', flat=True)
            # Hard-coding OfferContract on purpose to force correct annotations,
            # this will always be OfferContract instance
            locations |= self.get_locations('OfferContract', offer_contract_locations)
        return locations

    @property
    def inherited_locations(self):
        """
        Returns queryset of Location objects
        If `inherit_geos` is False, this will only return self.geo.locations
        """
        contract, class_name = self.get_contract_type()
        if self.inherit_geos:
            location_pks = contract.get_ancestors(include_self=True).filter(
                geo__locations__isnull=False).values_list('geo__locations__pk', flat=True)
            return self.get_locations(class_name, location_pks)
        location_pks = self.geo.locations.values_list('pk', flat=True)
        return self.get_locations(class_name, location_pks)

    @property
    def inherited_location_contracts(self):
        contract, class_name = self.get_contract_type()
        inherited_location_contracts = contract.get_ancestors(
            include_self=True).filter(geo__locations__isnull=False).distinct()
        return inherited_location_contracts

    def has_location(self, location):
        location = location.code if isinstance(location, Location) else location
        # TODO come back to this when we fix elastic
        # if settings.USE_ELASTIC:
        #     return self.check_geo_elastic_ancestors(location)
        return self.has_location_database(location)

    def has_location_database(self, location):
        location_exists = self.family_locations.filter(code=location).exists()
        if location_exists or not self.inherited_locations.exists():
            return True, []
        return False, [GeoLocationNotFoundException(self, location)]

    def check_geo_elastic_ancestors(self, location):
        elastic = ElasticSearchWrapper()
        vendability = []
        exceptions = []

        ancestors = self.get_ancestors(ascending=True, include_self=True)
        for ancestor in ancestors:
            loc_list = self.location_elastic_search(elastic, ancestor)
            if location in loc_list or not ancestor.geo.locations.exists():
                vendability.append(True)
            else:
                vendability.append(False)
                exceptions.append(GeoLocationNotFoundException(
                    ancestor, location))

        return any(vendability), exceptions

    @staticmethod
    def location_elastic_search(elastic, contract):
        res = elastic.conn.search(
            filter_path=['hits.hits._source'],
            size=elastic.DEFAULT_ROW_LIMIT,
            index=geos_constants.ES_GEOS_INDEX,
            q=['hash_id:{}'.format(contract.locations_hash_id)])
        if res.get('hits', {}).get('hits'):
            return [doc['_source']['code'] for doc in res['hits']['hits']]
        return {}


class BuyerContractChannelMixin(models.Model):
    channels = models.ManyToManyField(Channel, blank=True)

    class Meta:
        abstract = True

    @property
    def inherited_channels(self):
        inherited_channel_pks = self.get_ancestors(include_self=True).filter(
            channels__isnull=False).values_list('channels__pk', flat=True)
        return Channel.objects.filter(pk__in=inherited_channel_pks)

    def check_channels(self, partner_contract):
        if self.inherited_channels.filter(partnercontract=partner_contract).exists():
            return True, []
        return False, [buyer_exceptions.BuyerChannelRestrictedException(
            partner_contract, self)]


class SisterBrandMixin:
    def is_sister_brand(self, data):
        # exclude sister brands by offer id and previous lead submit
        sister_brand_contract = self.sister_brands(data)
        if sister_brand_contract:
            return True, [buyer_exceptions.ContractIsSisterBrand(
                sister_brand_contract)]
        return False, []

    def sister_brands(self, data):
        # grab list of offer ids passed in exclude_sister_brands_by_offer_id
        sister_brands_to_exclude = data.get(
            'exclude_sister_brands_by_offer_id', [])

        if isinstance(sister_brands_to_exclude, models.QuerySet):
            sister_brands_to_exclude = list(
                sister_brands_to_exclude.values_list('pk', flat=True))
        elif isinstance(sister_brands_to_exclude, str):
            sister_brands_to_exclude = list(sister_brands_to_exclude)

        # check for previously submitted leads by user
        if data.get('email'):
            submitted_leads = Lead.objects.filter(
                data__lead_data__email=data.get('email'), offer__pk__in=sister_brands_to_exclude)

            # extend list of offer ids with any previously submitted lead offer
            sister_brands_to_exclude.extend(
                submitted_leads.values_list('offer__pk', flat=True))

        # determine if self is sister contract from
        # exclude_sister_brands_by_offer_id list
        # buyer_contracts
        if hasattr(self, 'offer_contracts'):
            if self in self.__class__.objects.filter(
                    offer_contracts__offer__pk__in=sister_brands_to_exclude):
                return self
        # offer_contracts
        elif hasattr(self, 'offer'):
            if self in self.__class__.objects.filter(
                    offer__pk__in=sister_brands_to_exclude):
                return self
