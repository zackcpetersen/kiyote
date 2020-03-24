from django.db import models

from caps import constants


class Caps(models.Model):
    def __str__(self):
        return 'Caps: Month Caps {} Day Caps {}'.format(
            self.monthcap_set.count(),
            self.daycap_set.count(),
        )

    @property
    def day_caps(self):
        return self.daycap_set.all()

    @property
    def month_caps(self):
        return self.monthcap_set.all()


class DayCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    date = models.DateField()
    limit = models.IntegerField(null=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['day', 'parent'], name='unique_contract_day')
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
            models.UniqueConstraint(fields=['month', 'parent'], name='unique_contract_month')
        ]

    def __str__(self):
        return 'Month Cap {} {} Limit {}'.format(
            self.parent,
            self.date,
            self.limit
        )
