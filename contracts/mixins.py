import datetime
import pytz

from dateutil.relativedelta import relativedelta
from django.db import models
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncMonth
from django.db.models.signals import pre_save
from django.dispatch import receiver

from caps.models import Caps
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from forms.models import Form
from leads.models import Lead

# LEAVE IMPORTED TYPES EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from buyers.preprocessors import *
from deliveries.types import *


def check_contract_vertical(instance):
    if (parent := instance.parent) or instance.vertical:
        if parent and parent.vertical != instance.vertical:
            raise contract_exceptions.InheritedVerticalException()
        elif parent and parent.vertical and not instance.vertical:
            instance.vertical = parent.vertical
    else:
        raise contract_exceptions.VerticalRequiredException(instance)


@receiver(pre_save, sender='buyers.BuyerContract')
def check_buyer_contract_vertical(sender, instance, **kwargs):
    check_contract_vertical(instance)


@receiver(pre_save, sender='integrations.ApiIntegrationContract')
def check_integration_contract_vertical(sender, instance, **kwargs):
    check_contract_vertical(instance)


@receiver(pre_save, sender='contracts.Vertical')
def add_vertical_form(sender, instance, **kwargs):
    if not instance.form:
        instance.form = Form.objects.create()


@receiver(pre_save, sender='contracts.ContractRelation')
def check_contract_relations(sender, instance, **kwargs):
    """
    Check that either buyer_contract or integration_contract exists and NOT both
    """
    both_contracts = instance.buyer_contract and instance.integration_contract
    neither_contracts = not instance.buyer_contract and not instance.integration_contract
    if both_contracts or neither_contracts:
        raise contract_exceptions.ContractRelationException()


pre_save.connect(check_buyer_contract_vertical, sender='buyers.BuyerContract')
pre_save.connect(check_integration_contract_vertical, sender='integrations.ApiIntegrationContract')
pre_save.connect(add_vertical_form, sender='contracts.Vertical')
pre_save.connect(check_contract_relations, sender='contracts.ContractRelation')


class ContractFormMixin(models.Model):
    form = models.OneToOneField(Form, null=True, blank=True,
                                on_delete=models.SET_NULL)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.form is None:
            self.form = Form.objects.create()
        super(ContractFormMixin, self).save(*args, **kwargs)


class StatusMixin(models.Model):
    # todo is_active vendability check
    status = models.CharField(max_length=40,
                              choices=contract_constants.CONTRACT_STATUS_CHOICES,
                              default=contract_constants.STATUS_PAUSED)

    class Meta:
        abstract = True


class ScheduledStartMixin(models.Model):
    activate_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        abstract = True


class ContractDeliveriesMixin:
    """
    Only to be used with Buyer and Api Integration Contracts
    """

    def attempt_deliveries(self, lead_data):
        class_name = self.__class__.__name__
        if class_name in ['BuyerContract', 'ApiIntegrationContract']:
            deliveries = []
            for ancestor in self.get_ancestors(ascending=True, include_self=True):
                if ancestor.deliveries.exists():
                    for delivery in ancestor.deliveries.all().order_by('order'):
                        testing = True if ancestor.inherited_status == contract_constants.STATUS_TESTING else False
                        delivery_instance = eval(delivery.type)(lead_data, delivery, testing=testing)
                        deliveries.append(delivery_instance.deliver())
            return deliveries
        raise NotImplementedError('Deliveries mixin can only be used on Buyer and Api Integration Contracts')


class ContractBillingIdMixin(models.Model):
    billing_id = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        abstract = True


class ContractRelationCapsMixin(models.Model):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True,
                                related_name='caps_contract_relation')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.caps is None:  # see Caps.__bool__ method
            self.caps = Caps.objects.create()
        super(ContractRelationCapsMixin, self).save(*args, **kwargs)

    def is_capped(self, date=None):
        date = datetime.datetime.now() if date is None else date

        if self.caps:
            month_cap_result, month_exceptions = self.month_cap_is_capped(
                date=date)
            day_cap_result, day_exceptions = self.day_cap_is_capped(
                date=date)
            return any(
                [month_cap_result, day_cap_result]
            ), month_exceptions + day_exceptions

        return False, []

    def month_cap_is_capped(self, date):
        try:
            month_cap = self.caps.monthcap_set.get(date=date)
            leads = self.month_cap_leads_sold_count(month_cap)
            if leads >= month_cap.limit:
                return True, [contract_exceptions.ContractRelationIsCappedException(
                    leads, month_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(date=date)
            leads = self.day_cap_leads_sold_count(day_cap)
            if leads >= day_cap.limit:
                return True, [contract_exceptions.ContractRelationIsCappedException(
                    leads, day_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def date_lower(self, months, date):
        date_time = self.convert_to_datetime(date)
        return date_time.replace(day=1) - relativedelta(
            months=months)

    # returns queryset of all days in range and the leads associated with them
    def lead_count_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True)
        ).annotate(
            lead_date=TruncDay('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # returns queryset of all months in range and the leads associated with them
    def lead_count_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True)
        ).annotate(
            lead_date=TruncMonth('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    def month_cap_leads_count(self, month_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True),
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()

    def day_cap_leads_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True),
            created_at__year=day_cap.date.year,
            created_at__month=day_cap.date.month,
            created_at__day=day_cap.date.day).count()

    # returns queryset of all days in range and the leads associated with them
    def sold_leads_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True)
        ).annotate(
            sold_date=TruncDay('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # returns queryset of all months in range and the leads associated with them
    def sold_leads_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True)
        ).annotate(
            sold_date=TruncMonth('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    def month_cap_leads_sold_count(self, month_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True),
            sold_at__month=month_cap.date.month,
            sold_at__year=month_cap.date.year).count()

    def day_cap_leads_sold_count(self, day_cap):
        return Lead.objects.filter(
            offer__contract__parent__in=self.buyer_contract.get_descendants(
                include_self=True),
            campaign__contract__in=self.partner_contract.get_descendants(
                include_self=True),
            sold_at__year=day_cap.date.year,
            sold_at__month=day_cap.date.month,
            sold_at__day=day_cap.date.day).count()

    @staticmethod
    def convert_to_datetime(date):
        # Takes date object and converts to datetime with tzinfo
        return datetime.datetime(date.year, date.month, date.day, tzinfo=pytz.UTC)


class ContractWarmCallMixin(models.Model):
    warm_call_transfer = models.BooleanField(default=False)

    class Meta:
        abstract = True

    @property
    def inherited_warm_call_transfer(self):
        return self.get_ancestors(include_self=True).filter(warm_call_transfer=True).exists()
