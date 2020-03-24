from django.db import models

from caps.models import Caps
from forms.models import Form
from geos.models import Geo
from leads.models import Lead
import datetime


class BuyerContractFormMixin(models.Model):
    form = models.OneToOneField(Form, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='buyer_contract')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.form:
            self.form = Form.objects.create()
        super(BuyerContractFormMixin, self).save(*args, **kwargs)

    def search_form_is_valid(self, data, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.search_form_is_valid(data, False) for ancestor in self.get_ancestors(ascending=True, include_self=True)]
            return all(the_ansc)

        if self.form:
            form = self.form.generate_search_form(data)
            if form.is_valid():
                return True
            else:
                print(form.errors)
                return False
        else:
            return True

    def scrub_form_is_valid(self, data, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.scrub_form_is_valid(data, False) for ancestor in self.get_ancestors(ascending=True, include_self=True)]
            return all(the_ansc)

        if self.form:
            form = self.form.generate_scrub_form(data)
            if form.is_valid():
                return True
            else:
                print(form.errors)
                return False
        else:
            return True


class BuyerContractSuppressionMixin:
    def is_suppressed(self, partner_contract, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.is_suppressed(partner_contract, False) for ancestor in self.get_ancestors(ascending=True, include_self=True)]
            return any(the_ansc)

        return self.partner_contract_relation.filter(
            partner_contract=partner_contract, suppressed=True).exists()


class BuyerContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='buyer_contract')

    def is_capped(self, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.is_capped(False) for ancestor in self.get_ancestors(ascending=True, include_self=True)]
            return any(the_ansc)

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
            leads = Lead.objects.filter(
                offer__contract__in=self.get_descendants(),
                created_at__month=date.month,
                created_at__year=date.year).count()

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
            print("No Month Cap")
            return False

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(day=date)
            leads = Lead.objects.filter(
                offer__contract__in=self.get_descendants(),
                created_at__day=date.day).count()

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

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(BuyerContractCapsMixin, self).save(*args, **kwargs)

    class Meta:
        abstract = True


class BuyerContractGeosMixin(models.Model):
    geo = models.OneToOneField(Geo, on_delete=models.SET_NULL, null=True,
                               default=None, blank=True,
                               related_name='buyer_contract')

    def has_postal_code(self, postal_code, check_ancestors=True):
        if check_ancestors:
            the_ansc = [ancestor.has_postal_code(postal_code, False) for
                        ancestor in
                        self.get_ancestors(ascending=True, include_self=True)]
            return any(the_ansc)

        if self.geo.check_postal_code(postal_code).exists():
            return True

        return False

    def save(self, *args, **kwargs):
        if not self.geo:
            self.geo = Geo.objects.create()
        super(BuyerContractGeosMixin, self).save(*args, **kwargs)

    class Meta:
        abstract = True


