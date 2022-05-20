import datetime
import pytz

from dateutil.relativedelta import relativedelta
from django.db import models
from django.db.models import Count, Q
from django.db.models.functions import TruncDay, TruncMonth

from caps import exceptions as caps_exceptions
from caps.models import Caps
from leads.models import Lead


class ContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps, null=True, blank=True,
                                on_delete=models.SET_NULL)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.caps is None:
            self.caps = Caps.objects.create()
        super(ContractCapsMixin, self).save(*args, **kwargs)

    def is_capped(self, date=None, *args):

        date = date or datetime.datetime.now()
        # Handles checking caps if instance is ContractRelation
        if self.__class__.__name__ == 'ContractRelation':
            return self.handle_contract_relation(date)

        vendability = []
        exceptions = []

        contract, class_name = self.get_contract_type()
        existing_relevant_cap_filter = (
                Q(caps__monthcap__date__month=date.month, caps__monthcap__date__year=date.year) |
                Q(caps__monthcap__date__month=date.month, caps__daycap__date__day=date.day,
                  caps__daycap__date__year=date.year)
        )
        ancestors = contract.get_ancestors(include_self=True).filter(existing_relevant_cap_filter)

        if class_name == 'OfferContract' and self.caps:
            month_results, month_exceptions = self.month_cap_is_capped(date=date)
            day_results, day_exceptions = self.day_cap_is_capped(date=date)
            vendability.extend([month_results, day_results])
            exceptions.extend(month_exceptions + day_exceptions)

        for ancestor in ancestors:
            if ancestor.caps:
                ancestor_month_results, ancestor_month_exceptions = ancestor.month_cap_is_capped(date=date)
                ancestor_day_results, ancestor_day_exceptions = ancestor.day_cap_is_capped(date=date)
                vendability.extend([ancestor_month_results, ancestor_day_results])
                exceptions.extend(ancestor_month_exceptions + ancestor_day_exceptions)

        return any(vendability), exceptions

    def month_cap_is_capped(self, date):
        try:
            month_cap = self.caps.monthcap_set.get(date__month=date.month, date__year=date.year)
            leads_sold = self.month_cap_leads_sold_count(month_cap)
            if leads_sold >= month_cap.limit:
                return True, [caps_exceptions.ContractIsCappedException(
                    self, leads_sold, month_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(date__year=date.year, date__month=date.month, date__day=date.day)
            leads_sold = self.day_cap_leads_sold_count(day_cap)
            if leads_sold >= day_cap.limit:
                return True, [caps_exceptions.ContractIsCappedException(
                    self, leads_sold, day_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def date_lower(self, months, date):
        date_time = self.convert_to_datetime(date)
        return date_time.replace(day=1) - relativedelta(
            months=months)

    def handle_contract_relation(self, date):
        if self.caps:
            month_cap_result, month_exceptions = self.month_cap_is_capped(
                date=date)
            day_cap_result, day_exceptions = self.day_cap_is_capped(
                date=date)
            return any(
                [month_cap_result, day_cap_result]
            ), month_exceptions + day_exceptions
        else:
            return False, []

    def get_traversal(self):
        class_name = self.__class__.__name__
        if class_name == 'OfferContract':
            return Q(offer__contract=self)
        elif class_name == 'ApiIntegrationContract':
            return Q(api_contract=self)
        elif class_name == 'PartnerContract':
            return Q(campaign__contract__in=self.get_descendants(include_self=True))
        elif class_name == 'BuyerContract':
            return Q(offer__contract__parent__in=self.get_descendants(include_self=True))
        elif class_name == 'ContractRelation':
            if self.buyer_contract:
                return Q(offer__contract__parent__in=self.buyer_contract.get_descendants(
                    include_self=True),
                    campaign__contract__in=self.partner_contract.get_descendants(
                        include_self=True))
            elif self.integration_contract:
                return Q(api_contract=self.integration_contract,
                         campaign__contract__in=self.partner_contract.get_descendants(
                             include_self=True))

    # count of all leads from a given month cap
    def month_cap_leads_count(self, month_cap):
        return Lead.objects.filter(
            self.get_traversal(),
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_count(self, day_cap):
        return Lead.objects.filter(
            self.get_traversal(),
            created_at__year=day_cap.date.year,
            created_at__month=day_cap.date.month,
            created_at__day=day_cap.date.day).count()

    # returns queryset of all days in range and the leads associated with them
    def sold_leads_by_day_queryset(self, months, date):
        return Lead.objects.filter(
            self.get_traversal(),
            sold_at__gte=self.date_lower(months, date),
        ).annotate(
            sold_date=TruncDay('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # returns queryset of all months in range and the leads associated with them
    def sold_leads_by_month_queryset(self, months, date):
        return Lead.objects.filter(
            self.get_traversal(),
            sold_at__gte=self.date_lower(months, date),
        ).annotate(
            sold_date=TruncMonth('sold_at')).values(
            'sold_date').annotate(sold=Count('id')).values(
            'sold_date', 'sold')

    # count of all leads from a given month cap
    def month_cap_leads_sold_count(self, month_cap):
        return Lead.objects.filter(
            self.get_traversal(),
            sold_at__month=month_cap.date.month,
            sold_at__year=month_cap.date.year).count()

    # count of all leads from a given day cap
    def day_cap_leads_sold_count(self, day_cap):
        return Lead.objects.filter(
            self.get_traversal(),
            sold_at__year=day_cap.date.year,
            sold_at__month=day_cap.date.month,
            sold_at__day=day_cap.date.day).count()

    @staticmethod
    def convert_to_datetime(date):
        # Takes date object and converts to datetime with tzinfo
        return datetime.datetime(date.year, date.month, date.day,
                                 tzinfo=pytz.UTC)
