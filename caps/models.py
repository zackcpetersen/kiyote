import datetime

from dateutil.relativedelta import relativedelta
from django.db import models
from django.db.models import Sum
from django.db.models.functions import TruncDay, TruncMonth

from caps import constants


class Caps(models.Model):
    class Meta:
        verbose_name_plural = 'Caps'

    def __str__(self):
        return 'Caps: Month Caps {} Day Caps {} ({})'.format(
            self.monthcap_set.count(),
            self.daycap_set.count(),
            self.pk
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
    def date_lower(months, date):
        return date - relativedelta(months=months)

    def caps_count_by_day_queryset(self, months, date):
        return self.daycap_set.filter(date__gte=self.date_lower(
            months, date)).annotate(cap_date=TruncDay('date')).values(
            'cap_date').values('cap_date', 'id', 'limit')

    def caps_count_by_month_queryset(self, months, date):
        return self.monthcap_set.filter(date__gte=self.date_lower(
            months, date)).annotate(cap_date=TruncMonth('date')).values(
            'cap_date').values('cap_date', 'id', 'limit')


class DayCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    date = models.DateField()
    limit = models.IntegerField(null=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['date', 'parent'],
                                    name='unique_contract_day')
        ]

    def __str__(self):
        return 'Day Cap for {} Limit {}'.format(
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
        return 'Month Cap for {} Limit: {}'.format(
            '{}-{}'.format(self.date.strftime('%b'), self.date.year),
            self.limit
        )
