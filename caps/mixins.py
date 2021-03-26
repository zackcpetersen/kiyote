import datetime
import pytz

from dateutil.relativedelta import relativedelta
from django.db import models

from caps import exceptions as caps_exceptions
from caps.models import Caps


class ContractCapsMixin:
    def is_capped(self, check_ancestors=True, lead_stage=False, date=None):
        date = datetime.datetime.now() if date is None else date

        if check_ancestors:
            vendability = []
            exceptions = []

            if lead_stage:
                oc_is_vendable, oc_exceptions = self.is_capped(
                    check_ancestors=False, date=date)
                vendability.append(oc_is_vendable)
                exceptions.append(oc_exceptions)

                bc_parent = self.parent
                self.check_ancestors(bc_parent, vendability, exceptions, date)
                return any(vendability), exceptions
            else:
                self.check_ancestors(self, vendability, exceptions, date)
                return any(vendability), exceptions

        if self.caps:
            month_cap_result, month_exceptions = self.month_cap_is_capped(
                date=date)
            day_cap_result, day_exceptions = self.day_cap_is_capped(date=date)
            return any(
                [month_cap_result, day_cap_result]
            ), month_exceptions + day_exceptions

        return False, []

    @staticmethod
    def check_ancestors(contract, vendability, exceptions, date):
        the_ansc = [ancestor.is_capped(check_ancestors=False,
                                       date=date) for ancestor in
                    contract.get_ancestors(ascending=True, include_self=True)]
        for is_vendable, contract_exceptions in the_ansc:
            vendability.append(is_vendable)
            exceptions.extend(contract_exceptions)

    def month_cap_is_capped(self, date):
        try:
            month_cap = self.caps.monthcap_set.get(date=date)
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
            day_cap = self.caps.daycap_set.get(date=date)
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

    @staticmethod
    def convert_to_datetime(date):
        # Takes date object and converts to datetime with tzinfo
        return datetime.datetime(date.year, date.month, date.day,
                                 tzinfo=pytz.UTC)