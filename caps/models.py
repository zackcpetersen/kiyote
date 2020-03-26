from django.db import models


class Caps(models.Model):
    def __str__(self):
        return 'Caps: Month Caps {} Day Caps {}'.format(
            self.monthcap_set.count(),
            self.daycap_set.count(),
        )

    def __bool__(self):
        return self.daycap_set.exists() or self.monthcap_set.exists()


class DayCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    day = models.DateField()
    limit = models.IntegerField()

    def __str__(self):
        return 'Day Cap {} {} Limit {}'.format(
            self.parent,
            self.day,
            self.limit
        )


class MonthCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    month = models.DateField()
    limit = models.IntegerField()

    def __str__(self):
        return 'Month Cap {} {} Limit {}'.format(
            self.parent,
            self.month,
            self.limit
        )

