import datetime

from dateutil.relativedelta import relativedelta
from django.db import models
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncMonth
from django.db.models.signals import pre_save
from django.dispatch import receiver

from buyers.exceptions import BuyerChannelRestrictedException, \
    BuyerChannelNotAllowedException, BuyerContractIsCappedException, \
    BuyerContractIsSuppressedException, BuyerContractFormException, \
    BuyerContractDuplicateFieldException, BuyerContractGeoNotAllowedException
from caps.models import Caps
from deliveries.types import HttpPostDelivery, MockHttpPostDelivery
from forms.models import Form, OptionField, TextField
from geos.exceptions import GeoLocationNotFoundException
from geos.models import Geo
from leads.models import Lead
from partners.exceptions import PartnerChannelNotAllowedException
from partners.models import Channel


@receiver(pre_save, sender=OptionField)
def check_duplicate_option_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        ancestors = instance.form.buyer_contract.get_family()
        duplicate_field = OptionField.objects.filter(base_field=instance.base_field,
                                                     form__buyer_contract__in=ancestors).first()
        if duplicate_field:
            raise BuyerContractDuplicateFieldException(instance.form.buyer_contract,
                                                       duplicate_field.form.buyer_contract,
                                                       duplicate_field.base_field.name)


pre_save.connect(check_duplicate_option_field, sender=OptionField)


@receiver(pre_save, sender=TextField)
def check_duplicate_text_field(sender, instance, **kwargs):
    if hasattr(instance, 'form'):
        ancestors = instance.form.buyer_contract.get_family()
        duplicate_field = TextField.objects.filter(base_field=instance.base_field,
                                                   form__buyer_contract__in=ancestors).first()
        if duplicate_field:
            raise BuyerContractDuplicateFieldException(instance.form.buyer_contract,
                                                       duplicate_field.form.buyer_contract,
                                                       duplicate_field.base_field.name)


pre_save.connect(check_duplicate_text_field, sender=TextField)


@receiver(pre_save, sender=Geo)
def check_contract_family_locations(sender, instance, **kwargs):
    # need to check for instance buyer_contract due to issue with running db fixtures
    if instance.pk and hasattr(instance, 'buyer_contract'):
        contract_with_locations = instance.buyer_contract.get_family().filter(
            geo__locations__isnull=False).exclude(
            pk=instance.buyer_contract.pk).distinct()
        if contract_with_locations:
            raise BuyerContractGeoNotAllowedException(
                contract_with_locations, instance)


pre_save.connect(check_contract_family_locations, sender=Geo)


@receiver(pre_save, sender=Channel)
def check_buyer_contract_family_channels(sender, instance, **kwargs):
    if instance.pk and hasattr(instance, 'buyer_contract'):
        contract_with_channels = instance.buyer_contract.get_family().filter(
            channels__isnull=False).exclude(pk=instance.buyer_contract.pk).distinct()
        if contract_with_channels:
            raise BuyerChannelNotAllowedException(contract_with_channels, instance)


pre_save.connect(check_buyer_contract_family_channels, sender=Channel)


@receiver(pre_save, sender=Channel)
def check_partner_contract_family_channels(sender, instance, **kwargs):
    if instance.pk and hasattr(instance, 'partner_contract'):
        contract_with_channels = instance.partner_contract.get_family().filter(
            channels__isnull=False).exclude(pk=instance.partner_contract.pk).distinct()
        if contract_with_channels:
            raise PartnerChannelNotAllowedException(contract_with_channels, instance)


pre_save.connect(check_partner_contract_family_channels, sender=Channel)


class BuyerContractFormMixin(models.Model):
    form = models.OneToOneField(Form,
                                on_delete=models.SET_NULL,
                                null=True,
                                default=None,
                                blank=True,
                                related_name='buyer_contract')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.form:
            self.form = Form.objects.create()
        else:
            self.check_inherited_form_rules()

        super(BuyerContractFormMixin, self).save(*args, **kwargs)

    def check_inherited_form_rules(self):
        ancestors = self.get_ancestors(include_self=False)
        base_form_fields = [field.get_type_field.base_field
                            for field in self.form.fields.all()]
        for ancestor in ancestors:
            for ancestor_field in ancestor.form.fields.all():
                if ancestor_field.get_type_field.base_field in base_form_fields:
                    raise BuyerContractDuplicateFieldException(self, ancestor,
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
                return False, [BuyerContractFormException(self, form.errors)]
        else:
            return True, []

    def scrub_form_is_valid(self, data, check_ancestors=True):
        if check_ancestors:
            vendability = []
            exceptions = []
            the_ansc = [ancestor.scrub_form_is_valid(data, False)
                        for ancestor in self.get_ancestors(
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
                return False, [BuyerContractFormException(self, form.errors)]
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


class BuyerContractSuppressionMixin:
    def is_suppressed(self, partner_contract, check_ancestors=True):
        if check_ancestors:
            vendability = []
            exceptions = []
            the_ansc = [ancestor.is_suppressed(
                partner_contract, False) for ancestor in self.get_ancestors(
                ascending=True, include_self=True)]
            for is_vendable, exceptions in the_ansc:
                vendability.append(is_vendable)
                exceptions.extend(exceptions)
            return any(vendability), exceptions

        if self.partner_contract_relation.filter(
            partner_contract=partner_contract,
            suppressed=True).exists():
            return True, [BuyerContractIsSuppressedException(self, partner_contract)]

        return False, []


class BuyerContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                default=None,
                                blank=True,
                                related_name='buyer_contract')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(BuyerContractCapsMixin, self).save(*args, **kwargs)

    def is_capped(self, check_ancestors=True, date=None):
        date = datetime.datetime.now() if date is None else date

        if check_ancestors:
            vendability = []
            exceptions = []
            the_ansc = [ancestor.is_capped(check_ancestors=False) for ancestor in
                        self.get_ancestors(ascending=True, include_self=True)]
            for is_vendable, exceptions in the_ansc:
                vendability.append(is_vendable)
                exceptions.extend(exceptions)
            return any(vendability), exceptions

        if self.caps:
            month_cap_result, month_exceptions = self.month_cap_is_capped(date=date)
            day_cap_result, day_exceptions = self.day_cap_is_capped(date=date)
            return any(
                [month_cap_result, day_cap_result]
            ), month_exceptions + day_exceptions

        return False, []

    def month_cap_is_capped(self, date):
        try:
            month_cap = self.caps.monthcap_set.get(date=date)
            leads_sold = self.month_cap_leads_sold_count(month_cap)
            if leads_sold >= month_cap.limit:
                return True, [BuyerContractIsCappedException(self, leads_sold, month_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(date=date)
            leads_sold = self.day_cap_leads_sold_count(day_cap)
            if leads_sold >= day_cap.limit:
                return True, [BuyerContractIsCappedException(self, leads_sold, day_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    @staticmethod
    def date_lower(months, date):
        return date.replace(day=1) - relativedelta(
            months=months)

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
            offer__contract__in=self.get_descendants(include_self=True),
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__in=self.get_descendants(include_self=True),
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
            'sold_date').annotate(leads=Count('id')).values(
            'sold_date', 'leads')

    # returns queryset of all months in range and the leads associated with them
    def sold_leads_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            offer__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            sold_date=TruncMonth('sold_at')).values(
            'sold_date').annotate(leads=Count('id')).values(
            'sold_date', 'leads')

    # count of all leads from a given month cap
    def month_cap_leads_sold_count(self, month_cap):
        return Lead.objects.filter(
            offer__contract__in=self.get_descendants(include_self=True),
            sold_at__month=month_cap.date.month,
            sold_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_sold_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__in=self.get_descendants(include_self=True),
            sold_at__year=day_cap.date.year,
            sold_at__month=day_cap.date.month,
            sold_at__day=day_cap.date.day).count()


class BuyerContractGeosMixin(models.Model):
    geo = models.OneToOneField(Geo, on_delete=models.SET_NULL, null=True,
                               default=None, blank=True,
                               related_name='buyer_contract')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.geo:
            self.geo = Geo.objects.create()
        super(BuyerContractGeosMixin, self).save(*args, **kwargs)

    def has_location(self, location, check_ancestors=True):
        if check_ancestors:
            vendability = []
            exceptions = []
            ancestors = self.get_ancestors(ascending=True, include_self=True)
            for ancestor in ancestors:
                if not ancestor.geo or ancestor.geo.check_location(location).exists():
                    vendability.append(True)
                else:
                    vendability.append(False)
                    exceptions.append(GeoLocationNotFoundException(ancestor, location))
            if any(vendability):
                return True, []
            return False, exceptions

        if not self.geo or self.geo.check_location(location).exists():
            return True, []
        return False, [GeoLocationNotFoundException(self, location)]


class BuyerContractDeliveriesMixin:
    def attempt_delivery(self, lead_data):
        deliveries = []
        for ancestor in self.get_ancestors(ascending=True, include_self=True):
            if ancestor.deliveries.exists():
                for delivery in ancestor.deliveries.all():
                    delivery_type = eval(delivery.type)(lead_data, delivery)
                    deliveries.append(delivery_type.deliver())
        return deliveries


class BuyerContractChannelMixin:
    def check_channels(self, partner_contract):
        buyer_channels = [channel for ancestor in self.get_ancestors(
            ascending=True, include_self=True) for channel in ancestor.channels.all()]

        partner_channels = [ancestor.channel for ancestor in
                            partner_contract.get_ancestors(
                                ascending=True, include_self=True)]

        for channel in partner_channels:
            if channel in buyer_channels:
                return True, BuyerChannelRestrictedException(partner_contract, self)
        return False, []
