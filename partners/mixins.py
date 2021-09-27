import datetime
import pytz

import requests
from dateutil.relativedelta import relativedelta
from django.db import models
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncMonth
from django.db.models.signals import pre_save
from django.dispatch import receiver

from caps.models import Caps
from forms.models import Form
from leads.models import Lead
from partners.exceptions import PartnerChannelNotAllowedException
from partners.exceptions import PartnerContractIsCappedException, \
    PartnerContractIsSuppressedException


@receiver(pre_save, sender='partners.PartnerContract')
def check_partner_contract_family_channels(sender, instance, **kwargs):
    if instance.pk and instance.channel:
        contract_with_channels = instance.get_family().filter(
            channel__isnull=False).exclude(pk=instance.pk).distinct()
        if contract_with_channels:
            raise PartnerChannelNotAllowedException(
                instance, contract_with_channels.first(), instance.channel)


pre_save.connect(check_partner_contract_family_channels, sender='partners.PartnerContract')


class PartnerContractFormMixin(models.Model):
    form = models.OneToOneField(Form,
                                on_delete=models.SET_NULL,
                                null=True,
                                default=None,
                                blank=True,
                                related_name='partner_contract')

    class Meta:
        abstract = True


class PartnerContractSuppressionMixin:
    def is_suppressed(self, buyer_contract):
        if self.contract_relations.filter(
                buyer_contract=buyer_contract, suppressed=True).exists():
            return True, [PartnerContractIsSuppressedException(
                self, buyer_contract)]

        return False, []


class PartnerContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True,
                                related_name='partner_contract')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.caps is None:
            self.caps = Caps.objects.create()
        super(PartnerContractCapsMixin, self).save(*args, **kwargs)

    def is_capped(self, check_ancestors=True, date=None):
        date = datetime.datetime.now() if date is None else date

        if check_ancestors:
            vendability = []
            exceptions = []
            the_ansc = [ancestor.is_capped(check_ancestors=False, date=date)
                        for ancestor in self.get_ancestors(ascending=True,
                                                           include_self=True)]
            for is_vendable, exceptions in the_ansc:
                vendability.append(is_vendable)
                exceptions.extend(exceptions)
            return any(vendability), exceptions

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
                return True, [PartnerContractIsCappedException(
                    self, leads, month_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(date=date)
            leads = self.day_cap_leads_sold_count(day_cap)
            if leads >= day_cap.limit:
                return True, [PartnerContractIsCappedException(
                    self, leads, day_cap)]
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
            campaign__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncDay('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    # returns queryset of all months in range and the leads associated with them
    def lead_count_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months, date),
            campaign__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncMonth('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    def month_cap_leads_count(self, month_cap):
        leads = Lead.objects.filter(
            campaign__contract__in=self.get_descendants(include_self=True),
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()
        return leads

    def day_cap_leads_count(self, day_cap):
        leads = Lead.objects.filter(
            campaign__contract__in=self.get_descendants(include_self=True),
            created_at__year=day_cap.date.year,
            created_at__month=day_cap.date.month,
            created_at__day=day_cap.date.day).count()
        return leads

    # returns queryset of all days in range and the leads associated with them
    def sold_leads_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            campaign__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            sold_date=TruncDay('sold_at')).values(
            'sold_date').annotate(leads=Count('id')).values(
            'sold_date', 'leads')

    # returns queryset of all months in range and the leads associated with them
    def sold_leads_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            sold_at__gte=self.date_lower(months, date),
            campaign__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            sold_date=TruncMonth('sold_at')).values(
            'sold_date').annotate(leads=Count('id')).values(
            'sold_date', 'leads')

    def month_cap_leads_sold_count(self, month_cap):
        return Lead.objects.filter(
            campaign__contract__in=self.get_descendants(include_self=True),
            sold_at__month=month_cap.date.month,
            sold_at__year=month_cap.date.year).count()

    def day_cap_leads_sold_count(self, day_cap):
        return Lead.objects.filter(
            campaign__contract__in=self.get_descendants(include_self=True),
            sold_at__year=day_cap.date.year,
            sold_at__month=day_cap.date.month,
            sold_at__day=day_cap.date.day).count()

    @staticmethod
    def convert_to_datetime(date):
        # Takes date object and converts to datetime with tzinfo
        return datetime.datetime(date.year, date.month, date.day, tzinfo=pytz.UTC)


class PartnerContractPingBackMixin(models.Model):
    ping_back_url = models.URLField(
        null=True, blank=True,
        help_text='Fields available: [LEAD_ID, CAMPAIGN, '
                  'STATUS, PAYOUT, SUB_CAMPAIGN, SUB_CAMPAIGN_2]')

    class Meta:
        abstract = True

    def ping_back(self, lead):
        ping_back_data = {
            'LEAD_ID': lead.pk,
            'CAMPAIGN': lead.campaign.code,
            'STATUS': 'successful' if lead.sold_at else 'failed',
            'PAYOUT': lead.payout,
            'SUB_CAMPAIGN': lead.lead_data.get('sub_campaign'),
            'SUB_CAMPAIGN_2': lead.lead_data.get('sub_campaign_2')
        }

        if self.ping_back_url:
            formatted_url = self.ping_back_url.format(ping_back_data)
            response = requests.get(formatted_url)
            return True, response
        else:
            return False, []
