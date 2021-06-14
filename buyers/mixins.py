from django.conf import settings
from django.db import models
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncMonth
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from buyers import exceptions as buyer_exceptions
from caps.mixins import ContractCapsMixin
from caps.models import Caps
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from deliveries.types import HttpPostDelivery, MockHttpPostDelivery
from forms.models import BooleanField, Form, OptionField, TextField
from geos import constants as geos_constants
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from geos.exceptions import GeoLocationNotFoundException
from geos.models import Geo
from leads.models import Lead
from locations.models import Location


def check_buyer_contract_dupe(instance, field_type):
    family = instance.form.buyercontract.get_family()
    duplicate_field = field_type.objects.filter(
        base_field=instance.base_field,
        form__buyercontract__in=family).first()
    if duplicate_field and duplicate_field != instance:
        raise contract_exceptions.ContractDuplicateFieldException(
            instance.form.buyercontract,
            duplicate_field.form.buyercontract,
            duplicate_field.base_field.name)


def check_offer_contract_dupe(instance, field_type):
    family = instance.form.offercontract.get_family()
    duplicate_field = field_type.objects.filter(
        base_field=instance.base_field,
        form__offercontract__in=family).first()
    if duplicate_field and duplicate_field != instance:
        raise contract_exceptions.ContractDuplicateFieldException(
            instance.form.offercontract,
            duplicate_field.form.offercontract,
            duplicate_field.base_field.name)


@receiver(pre_save, sender=BooleanField)
def check_duplicate_boolean_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        if hasattr(instance.form, 'buyercontract'):
            check_buyer_contract_dupe(instance, BooleanField)
        elif hasattr(instance.form, 'offercontract'):
            check_offer_contract_dupe(instance, BooleanField)


@receiver(pre_save, sender=OptionField)
def check_duplicate_option_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        if hasattr(instance.form, 'buyercontract'):
            check_buyer_contract_dupe(instance, OptionField)
        elif hasattr(instance.form, 'offercontract'):
            check_offer_contract_dupe(instance, OptionField)


@receiver(pre_save, sender=TextField)
def check_duplicate_text_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        if hasattr(instance.form, 'buyercontract'):
            check_buyer_contract_dupe(instance, TextField)
        elif hasattr(instance.form, 'offercontract'):
            check_offer_contract_dupe(instance, TextField)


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
pre_save.connect(check_contract_family_locations, sender=Geo)
pre_save.connect(check_buyer_contract_family_channels, sender='buyers.BuyerContract')
pre_save.connect(check_ancestor_buyer_group, sender='buyers.BuyerContract')
post_save.connect(remove_descendant_buyer_groups, sender='buyers.BuyerContract')


class ContractFormMixin(models.Model):
    form = models.OneToOneField(Form,
                                on_delete=models.SET_NULL,
                                null=True,
                                default=None,
                                blank=True,
                                related_name='%(class)s')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.form:
            self.form = Form.objects.create()
            super(ContractFormMixin, self).save(*args, **kwargs)
        else:
            super(ContractFormMixin, self).save(*args, **kwargs)
            self.check_inherited_form_rules()

    def check_inherited_form_rules(self):
        ancestors = self.get_ancestors()
        base_form_fields = [field.get_type_field.base_field
                            for field in self.form.fields.all()]
        for ancestor in ancestors:
            for ancestor_field in ancestor.form.fields.all():
                if ancestor_field.get_type_field.base_field in base_form_fields:
                    raise buyer_exceptions.ContractDuplicateFieldException(
                        self, ancestor,
                        ancestor_field.get_type_field.base_field.name)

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

    def generate_delivery_form(self, data):
        mappings = {}
        ansc_forms = [ancestor.form.generate_delivery_data(data) for ancestor in
                      self.get_ancestors(ascending=True, include_self=True)]

        for form in ansc_forms:
            if form:
                mappings.update({field_name: field.initial for (
                    field_name, field) in form.fields.items()})

        return mappings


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
                exceptions.append(exceptions_list)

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


class OfferContractCapsMixin(models.Model, ContractCapsMixin):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True,
                                default=None,
                                related_name='%(class)s')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(OfferContractCapsMixin, self).save(*args, **kwargs)

    # returns queryset of all days in range and the leads associated with them
    def lead_count_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            offer__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncDay('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # returns queryset of all months in range and the leads associated with them
    def lead_count_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            offer__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncMonth('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # count of all leads from a given month cap
    def month_cap_leads_count(self, month_cap):
        return Lead.objects.filter(
            offer__contract__in=self.get_descendants(
                include_self=True),
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__in=self.get_descendants(
                include_self=True),
            created_at__year=day_cap.date.year,
            created_at__month=day_cap.date.month,
            created_at__day=day_cap.date.day).count()

    # returns queryset of all days in range and the leads associated with them
    def sold_leads_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            offer__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            sold_date=TruncDay('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # returns queryset of all months in range and the leads associated with them
    def sold_leads_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            offer__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            sold_date=TruncMonth('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # count of all leads from a given month cap
    def month_cap_leads_sold_count(self, month_cap):
        return Lead.objects.filter(
            offer__contract__in=self.get_descendants(
                include_self=True),
            sold_at__month=month_cap.date.month,
            sold_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_sold_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__in=self.get_descendants(
                include_self=True),
            sold_at__year=day_cap.date.year,
            sold_at__month=day_cap.date.month,
            sold_at__day=day_cap.date.day).count()


class BuyerContractCapsMixin(models.Model, ContractCapsMixin):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True,
                                default=None,
                                related_name='%(class)s')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(BuyerContractCapsMixin, self).save(*args, **kwargs)

    # returns queryset of all days in range and the leads associated with them
    def lead_count_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncDay('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # returns queryset of all months in range and the leads associated with them
    def lead_count_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncMonth('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # count of all leads from a given month cap
    def month_cap_leads_count(self, month_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.get_descendants(
                include_self=True),
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.get_descendants(
                include_self=True),
            created_at__year=day_cap.date.year,
            created_at__month=day_cap.date.month,
            created_at__day=day_cap.date.day).count()

    # returns queryset of all days in range and the leads associated with them
    def sold_leads_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.get_descendants(include_self=True)
        ).annotate(
            sold_date=TruncDay('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # returns queryset of all months in range and the leads associated with them
    def sold_leads_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.get_descendants(include_self=True)
        ).annotate(
            sold_date=TruncMonth('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # count of all leads from a given month cap
    def month_cap_leads_sold_count(self, month_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.get_descendants(
                include_self=True),
            sold_at__month=month_cap.date.month,
            sold_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_sold_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.get_descendants(
                include_self=True),
            sold_at__year=day_cap.date.year,
            sold_at__month=day_cap.date.month,
            sold_at__day=day_cap.date.day).count()


class ContractGeosMixin(models.Model):
    geo = models.OneToOneField(Geo, on_delete=models.SET_NULL, null=True,
                               default=None, blank=True,
                               related_name='%(class)s')
    toggle_geo_inheritance = models.BooleanField(default=True)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.geo:
            self.geo = Geo.objects.create()
        super(ContractGeosMixin, self).save(*args, **kwargs)

    @property
    def inherited_locations(self):
        """
        If self is an OfferContract, this WILL NOT return
        self.geo.locations - only parent/ancestor locations

        Returns queryset of Location objects
        """
        contract, class_name = self.get_contract_type()
        contracts = contract.get_ancestors(include_self=True).filter(
            geo__locations__isnull=False).distinct()
        inherited_locations = Location.objects.none()
        for contract in contracts:
            # since buyercontract and offercontract are two separate models
            # which inherit base contract, need to annotate using specific
            # model names
            if hasattr(contract, 'buyercontract'):
                contract_id_reference = 'geo__buyercontract__id'
                contract_name_reference = 'geo__buyercontract__name'
            else:
                contract_id_reference = 'geo__offercontract__id'
                contract_name_reference = 'geo__offercontract__name'
            inherited_locations |= contract.geo.locations.annotate(
                contract_id=models.F(contract_id_reference),
                contract_name=models.F(contract_name_reference))
        return inherited_locations

    @property
    def inherited_location_contracts(self):
        contract, class_name = self.get_contract_type()
        inherited_location_contracts = contract.get_ancestors(
            include_self=True).filter(geo__locations__isnull=False).distinct()
        return inherited_location_contracts

    def has_location(self, location, check_ancestors=True, lead_stage=False):
        if settings.USE_ELASTIC:
            return self.has_location_elastic(location,
                                             check_ancestors=check_ancestors,
                                             lead_stage=lead_stage)
        else:
            return self.has_location_database(location,
                                              check_ancestors=check_ancestors,
                                              lead_stage=lead_stage)

    def has_location_database(self, location, check_ancestors=True,
                              lead_stage=False):
        vendability = []
        exceptions = []
        if check_ancestors:
            if lead_stage:
                if not self.geo or self.geo.check_location(location).exists():
                    vendability.append(True)
                else:
                    vendability.append(False)
                    exceptions.append(GeoLocationNotFoundException(self, location))

                self.check_geo_database_ancestors(
                    location, self.parent, vendability, exceptions)
                return any(vendability), exceptions
            else:
                self.check_geo_database_ancestors(
                    location, self, vendability, exceptions)
                return any(vendability), exceptions

        if not self.geo or self.geo.check_location(location).exists():
            return True, []

        return False, [GeoLocationNotFoundException(self, location)]

    def has_location_elastic(self, location, check_ancestors=True,
                             lead_stage=False):
        elastic = ElasticSearchWrapper()

        if check_ancestors:
            vendability = []
            exceptions = []

            if lead_stage:
                loc_list = self.location_elastic_search(elastic, self)
                if not self.geo or location.code in loc_list:
                    vendability.append(True)
                else:
                    vendability.append(False)
                    exceptions.append(GeoLocationNotFoundException(self, location))

                self.check_geo_elastic_ancestors(location, elastic, self.parent,
                                                 vendability, exceptions)
                return any(vendability), exceptions
            else:
                self.check_geo_elastic_ancestors(location, elastic, self,
                                                 vendability, exceptions)
                loc_list = self.location_elastic_search(elastic, self)
                if not self.geo or location.code in loc_list:
                    return any(vendability), exceptions

        return False, [GeoLocationNotFoundException(self, location)]

    @staticmethod
    def check_geo_database_ancestors(location, contract, vendability, exceptions):
        ancestors = contract.get_ancestors(ascending=True, include_self=True)
        for ancestor in ancestors:
            if not ancestor.geo or ancestor.geo.check_location(
                    location).exists():
                vendability.append(True)
            else:
                vendability.append(False)
                exceptions.append(GeoLocationNotFoundException(ancestor,
                                                               location))

    @staticmethod
    def check_geo_elastic_ancestors(location, elastic, contract, vendability,
                                exceptions):
        ancestors = contract.get_ancestors(ascending=True,
                                           include_self=True)
        for ancestor in ancestors:
            loc_list = contract.location_elastic_search(elastic, ancestor)
            if not ancestor.geo or location.code in loc_list:
                vendability.append(True)
            else:
                vendability.append(False)
                exceptions.append(GeoLocationNotFoundException(
                    ancestor, location))

    @staticmethod
    def location_elastic_search(elastic, contract):
        res = elastic.conn.search(
            filter_path=['hits.hits._source'],
            size=elastic.DEFAULT_ROW_LIMIT,
            index=geos_constants.ES_GEOS_INDEX,
            q=['hash_id:{}'.format(contract.locations_hash_id)])
        loc_list = [doc['_source']['code'] for doc in res['hits']['hits']]
        return loc_list


class BuyerContractDeliveriesMixin:
    def attempt_delivery(self, lead_data):
        deliveries = []
        for ancestor in self.get_ancestors(ascending=True, include_self=True):
            if ancestor.deliveries.exists():
                for delivery in ancestor.deliveries.all():
                    testing = True if ancestor.status == contract_constants.STATUS_TESTING else False
                    delivery_type = eval(delivery.type)(lead_data, delivery, testing=testing)
                    deliveries.append(delivery_type.deliver())
        return deliveries


class BuyerContractChannelMixin(models.Model):
    def check_channels(self, partner_contract, check_ancestors=True):
        if check_ancestors:
            vendability = []
            exceptions = []

            the_ansc = [ancestor.check_channels(partner_contract, False) for ancestor
                        in self.get_ancestors(ascending=True, include_self=True)]
            for is_vendable, exception in the_ansc:
                vendability.append(is_vendable)
                exceptions.append(exception)
            return any(vendability), exceptions

        if self.channels.filter(partnercontract=partner_contract).exists():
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
        exclude_sister_brands_by_offer_id = data.get(
            'exclude_sister_brands_by_offer_id')

        # check for previously submitted leads by user
        if data.get('email'):
            submitted_leads = Lead.objects.filter(
                data__email=data.get('email'))

            # extend list of offer ids with any previously submitted lead offer
            exclude_sister_brands_by_offer_id.extend(
                submitted_leads.values_list('offer__pk', flat=True))

        # determine if self is sister contract from
        # exclude_sister_brands_by_offer_id list
        # buyer_contracts
        if hasattr(self, 'offer_contracts'):
            if self in self.__class__.objects.filter(
                    offer_contracts__offer__pk__in=exclude_sister_brands_by_offer_id):
                return self
        # offer_contracts
        elif hasattr(self, 'offer'):
            if self in self.__class__.objects.filter(
                    offer__pk__in=exclude_sister_brands_by_offer_id):
                return self


class MinimumRplMixin:
    def is_below_minimum_rpl(self, partner_contract, contract_rpl):
        if partner_contract.minimum_rpl:
            if contract_rpl < partner_contract.minimum_rpl:
                return True, [buyer_exceptions.ContractIsBelowMinimumRpl(self)]
        return False, []
