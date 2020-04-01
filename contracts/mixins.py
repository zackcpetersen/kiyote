from django.db import models
import datetime

from contracts.exceptions import ContractRelationIsCappedException

from caps.models import Caps
from leads.models import Lead


class ContractRelationCapsMixin(models.Model):
    caps = models.OneToOneField(Caps, on_delete=models.SET_NULL, null=True, default=True, blank=True,
                                related_name='caps_contract_relation')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(ContractRelationCapsMixin, self).save(*args, **kwargs)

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
                return True, [ContractRelationIsCappedException(leads, month_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def day_cap_is_capped(self, date):
        try:
            day_cap = self.caps.daycap_set.get(date=date)
            leads = self.day_cap_leads_count(day_cap)
            if leads >= day_cap.limit:
                return True, [ContractRelationIsCappedException(leads, day_cap)]
            else:
                return False, []

        except models.ObjectDoesNotExist:
            return False, []

    def month_cap_leads_count(self, month_cap):
        leads = Lead.objects.filter(offer__contract__in=self.buyer_contract.get_descendants(include_self=True),
                                    campaign__contract__in=self.partner_contract.get_descendants(include_self=True),
                                    created_at__month=month_cap.date.month,
                                    created_at__year=month_cap.date.year).count()
        return leads

    def day_cap_leads_count(self, day_cap):
        leads = Lead.objects.filter(offer__contract__in=self.buyer_contract.get_descendants(include_self=True),
                                    campaign__contract__in=self.partner_contract.get_descendants(include_self=True),
                                    created_at__year=day_cap.date.year,
                                    created_at__month=day_cap.date.month,
                                    created_at__day=day_cap.date.day).count()
        return leads
