from django.db import models

from caps import constants

from dateutil.relativedelta import relativedelta
import datetime
from django.db.models.functions import TruncDay, TruncMonth
from django.db.models import Count, Sum


class Caps(models.Model):
    def __str__(self):
        return 'Caps: Month Caps {} Day Caps {}'.format(
            self.monthcap_set.count(),
            self.daycap_set.count(),
        )

    def __bool__(self):
        return self.daycap_set.exists() or self.monthcap_set.exists()

    @property
    def day_caps(self):
        return self.daycap_set.all()

    @property
    def month_caps(self):
        return self.monthcap_set.all()

    @staticmethod
    def date_lower(months):
        return datetime.date.today().replace(day=1) - relativedelta(
            months=months)

    def caps_count_by_day(self, months):
        return self.daycap_set.filter(date__gte=self.date_lower(
            months)).annotate(cap_date=TruncDay('date')).values(
            'cap_date').annotate(limit=Sum('limit')).values('cap_date', 'limit')

    def caps_count_by_month(self, months):
        return self.monthcap_set.filter(date__gte=self.date_lower(
            months)).annotate(cap_date=TruncMonth('date')).values(
            'cap_date').annotate(limit=Sum('limit')).values('cap_date', 'limit')


class DayCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    date = models.DateField()
    limit = models.IntegerField(null=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['day', 'parent'],
                                    name='unique_contract_day')
        ]

    def __str__(self):
        return 'Day Cap {} {} Limit {}'.format(
            self.parent,
            self.date,
            self.limit
        )


class MonthCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    date = models.DateField(choices=constants.MONTH_CAP_OPTIONS)
    limit = models.IntegerField(null=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['date', 'parent'],
                                    name='unique_contract_month')
        ]

    def __str__(self):
        return 'Month Cap {} {} Limit {}'.format(
            self.parent,
            self.date,
            self.limit
        )
