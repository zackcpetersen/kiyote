import datetime

from django.db import models

from caps.models import Caps
from forms.models import Form
from leads.models import Lead


class BuyerContractFormMixin(models.Model):
    form = models.OneToOneField(Form, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='buyer_contract')

    def search_form_is_valid(self, data, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.search_form_is_valid(data, False) for ancestor in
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
            the_ansc = [ancestor.is_suppressed(partner_contract, False) for ancestor in
                        self.get_ancestors(ascending=True, include_self=True)]
            return all(the_ansc)

        return self.partner_contract_relation.filter(
            partner_contract=partner_contract, suppressed=True).exists()


class BuyerContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='buyer_contract')

    def is_capped(self, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.is_capped(False) for ancestor in self.get_ancestors(ascending=True, include_self=True)]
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
            month_cap = self.caps.monthcap_set.get(month__month=date.month)
            leads = self.get_month_cap_leads(month_cap)

            if leads >= month_cap.limit:
                print("Month Cap {} more than or equal to leads total {}".format(
                    month_cap.limit,
                    leads))
                return True
            else:
                print("Month Cap {} less than leads total {}".format(month_cap.limit,
                                                                     leads))
                return False

        except models.ObjectDoesNotExist:
            # print("No Month Cap")
            return False

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(day=date)
            leads = self.get_day_cap_leads(day_cap)

            if leads >= day_cap.limit:
                print("Day Cap {} more than or equal to leads total {}".format(day_cap.limit,
                                                                               leads))
                return True
            else:
                print("Day Cap {} less than leads total {}".format(
                    day_cap.limit,
                    leads))
                return False

        except models.ObjectDoesNotExist:
            print("No Day Cap")
            return False

    class Meta:
        abstract = True

    def get_month_cap_leads(self, month_cap):
        leads = Lead.objects.filter(offer__contract__in=self.get_descendants(include_self=True),
                                    created_at__month=month_cap.month.month,
                                    created_at__year=month_cap.month.year).count()
        return leads

    def get_day_cap_leads(self, day_cap):
        leads = Lead.objects.filter(offer__contract__in=self.get_descendants(include_self=True),
                                    created_at__day=day_cap.day.day).count()
        return leads
