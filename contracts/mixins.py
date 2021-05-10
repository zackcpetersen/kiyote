import datetime
import pytz

from dateutil.relativedelta import relativedelta
from django.db import models
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncMonth

from caps.models import Caps
from contracts import constants
from contracts import exceptions as contract_exceptions
from forms.models import Form
from leads.models import Lead


class StatusMixin(models.Model):
    status = models.CharField(max_length=40,
                              choices=constants.CONTRACT_STATUS_CHOICES,
                              default=constants.STATUS_PAUSED)

    class Meta:
        abstract = True


class ScheduledStartMixin(models.Model):
    scheduled_start = models.DateField(blank=True, null=True)

    class Meta:
        abstract = True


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
                    raise contract_exceptions.ContractDuplicateFieldException(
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
                return False, [contract_exceptions.ContractFormException(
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
                return False, [contract_exceptions.ContractFormException(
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


class ContractRelationCapsMixin(models.Model):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                default=True,
                                blank=True,
                                related_name='caps_contract_relation')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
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
