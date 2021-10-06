from django.db import models
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncMonth

from caps.mixins import ContractCapsMixin
from caps.models import Caps
from integrations import exceptions as integration_exceptions
from leads.models import Lead

# LEAVE IMPORTED CONTROLLERS EVEN THOUGH THEY APPEAR TO NOT BE USED - SEE `eval()` BELOW
from integrations.controllers.leadcurrent.forms import LeadCurrentSearchForm
from integrations.controllers.leadhoop.forms import LeadHoopSearchForm


class ApiIntegrationContractCapsMixin(models.Model, ContractCapsMixin):
    caps = models.OneToOneField(Caps, null=True, blank=True,
                                on_delete=models.SET_NULL)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.caps is None:
            self.caps = Caps.objects.create()
        super(ApiIntegrationContractCapsMixin, self).save(*args, **kwargs)

    # returns queryset of all days in range and the leads associated with them
    # TODO these methods can probably be put into a base class and reused by all calendars
    #  (see analytics for how to pass traversals as a param)
    def lead_count_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            api_contract=self
        ).annotate(
            lead_date=TruncDay('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # returns queryset of all months in range and the leads associated with them
    def lead_count_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            api_contract=self
        ).annotate(
            lead_date=TruncMonth('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # count of all leads from a given month cap
    def month_cap_leads_count(self, month_cap):
        return Lead.objects.filter(
            api_contract=self,
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_count(self, day_cap):
        return Lead.objects.filter(
            api_contract=self,
            created_at__year=day_cap.date.year,
            created_at__month=day_cap.date.month,
            created_at__day=day_cap.date.day).count()

    # returns queryset of all days in range and the leads associated with them
    def sold_leads_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            api_contract=self
        ).annotate(
            sold_date=TruncDay('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # returns queryset of all months in range and the leads associated with them
    def sold_leads_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            api_contract=self
        ).annotate(
            sold_date=TruncMonth('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # count of all leads from a given month cap
    def month_cap_leads_sold_count(self, month_cap):
        return Lead.objects.filter(
            api_contract=self,
            sold_at__month=month_cap.date.month,
            sold_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_sold_count(self, day_cap):
        return Lead.objects.filter(
            api_contract=self,
            sold_at__year=day_cap.date.year,
            sold_at__month=day_cap.date.month,
            sold_at__day=day_cap.date.day).count()


class ApiIntegrationContractChannelMixin(models.Model):
    channels = models.ManyToManyField('partners.Channel', blank=True)

    class Meta:
        abstract = True

    def check_channels(self, partner_contract):
        if self.channels.filter(partnercontract=partner_contract).exists():
            return True, []
        return False, [integration_exceptions.ApiIntegrationChannelRestrictedException(
            partner_contract, self)]


class ApiIntegrationFormValidMixin:
    def integration_form_is_valid(self, data):
        form = eval(self.apiintegration.integration_type.form)(data)
        if form.is_valid():
            return True, []
        return False, [integration_exceptions.FormInvalidException(form.errors)]

    def integration_custom_form_is_valid(self, data):
        form = self.form.generate_scrub_form(data)
        if form.is_valid():
            return True, []
        return False, [integration_exceptions.FormInvalidException(form.errors)]
