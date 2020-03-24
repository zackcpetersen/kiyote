import datetime

from dateutil.relativedelta import relativedelta
from django.db import models
from django.db.models import Count

from caps.models import Caps
from forms.models import Form
from leads.models import Lead

from django.db.models.functions import TruncDay, TruncMonth


class BuyerContractFormMixin(models.Model):
    form = models.OneToOneField(Form,
                                on_delete=models.SET_NULL,
                                null=True,
                                default=None,
                                blank=True,
                                related_name='buyer_contract')

    def search_form_is_valid(self, data, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.search_form_is_valid(data, False)
                        for ancestor in
                        self.get_ancestors(ascending=True, include_self=True)]
            return all(the_ansc)

        if self.form:
            form = self.form.generate_search_form(data)
            if form.is_valid():
                return True
            else:
                return False
        else:
            return True

    class Meta:
        abstract = True


class BuyerContractSuppressionMixin:
    def is_suppressed(self, partner_contract, check_ancestors=True):
        if check_ancestors:
            the_ansc = [
                ancestor.is_suppressed(partner_contract, False) for ancestor in
                self.get_ancestors(ascending=True, include_self=True)]
            return all(the_ansc)

        return self.partner_contract_relation.filter(
            partner_contract=partner_contract, suppressed=True).exists()


class BuyerContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                default=None,
                                blank=True,
                                related_name='buyer_contract')

    def is_capped(self, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.is_capped(False) for ancestor in
                        self.get_ancestors(ascending=True, include_self=True)]
            return all(the_ansc)

        if self.caps:
            now = datetime.datetime.now()
            if self.month_cap_is_capped(now):
                return True
            else:
                if self.day_cap_is_capped(now):
                    return True
        return False

    def month_cap_is_capped(self, date):
        try:
            month_cap = self.caps.monthcap_set.get(date__month=date.month)
            leads = self.get_month_cap_leads(month_cap)

            if leads >= month_cap.limit:
                print(
                    "Month Cap {} more than or equal to leads total {}".format(
                        month_cap.limit, leads))
                return True
            else:
                print("Month Cap {} less than leads total {}".format(
                    month_cap.limit, leads))
                return False

        except models.ObjectDoesNotExist:
            print("No Month Cap")
            return False

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(date=date)
            leads = self.get_day_cap_leads(day_cap)

            if leads >= day_cap.limit:
                print("Day Cap {} more than or equal to leads total {}".format(
                    day_cap.limit, leads))
                return True
            else:
                print("Day Cap {} less than leads total {}".format(
                    day_cap.limit, leads))
                return False

        except models.ObjectDoesNotExist:
            print("No Day Cap")
            return False

    @staticmethod
    def date_lower(months):
        return datetime.date.today().replace(day=1) - relativedelta(
            months=months)

    def lead_count_by_day(self, months):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months),
            offer__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncDay('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    def lead_count_by_month(self, months):
        return Lead.objects.filter(
            created_at__gte=self.date_lower(months),
            offer__contract__in=self.get_descendants(include_self=True)
        ).annotate(
            lead_date=TruncMonth('created_at')).values(
            'lead_date').annotate(leads=Count('id')).values(
            'lead_date', 'leads')

    class Meta:
        abstract = True

    def get_month_cap_leads(self, month_cap):
        leads = Lead.objects.filter(
            offer__contract__in=self.get_descendants(include_self=True),
            created_at__month=month_cap.date.month,
            created_at__year=month_cap.date.year).count()
        return leads

    def get_day_cap_leads(self, day_cap):
        leads = Lead.objects.filter(
            offer__contract__in=self.get_descendants(include_self=True),
            created_at__day=day_cap.date.day).count()
        return leads
