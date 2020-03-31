from django.db import models

import datetime

from caps.models import Caps
from forms.models import Form
from leads.models import Lead


class PartnerContractFormMixin(models.Model):
    form = models.OneToOneField(Form, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='partner_contract')

    class Meta:
        abstract = True


class PartnerContractSuppressionMixin:
    def is_suppressed(self, buyer_contract):
        return self.buyer_contract_relation.filter(buyer_contract=buyer_contract, suppressed=True).exists()


class PartnerContractCapsMixin(models.Model):
    caps = models.OneToOneField(Caps, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='partner_contract')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(PartnerContractCapsMixin, self).save(*args, **kwargs)

    def is_capped(self):
        if self.caps:
            now = datetime.datetime.now()
            month_cap_result, month_exceptions = self.month_cap_is_capped(now)
            day_cap_result, day_exceptions = self.day_cap_is_capped(now)
            return any(
                [month_cap_result, day_cap_result]
            ), month_exceptions + day_exceptions

        return False, []

    def month_cap_is_capped(self, date):
        try:
            month_cap = self.caps.monthcap_set.get(date=date)
            leads = self.month_cap_leads_count(month_cap)
            if leads >= month_cap.limit:
                return True, []  # PartnerContractIsCappedException(self, leads, month_cap)
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(date=date)
            leads = self.day_cap_leads_count(day_cap)
            if leads >= day_cap.limit:
                return True, []  # PartnerContractIsCappedException(self, leads, day_cap)
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def month_cap_leads_count(self, month_cap):
        leads = Lead.objects.filter(campaign__contract__in=self.get_descendants(include_self=True),
                                    created_at=month_cap.date).count()
        return leads

    def day_cap_leads_count(self, day_cap):
        leads = Lead.objects.filter(campaign__contract__in=self.get_descendants(include_self=True),
                                    created_at=day_cap.date).count()
        return leads
