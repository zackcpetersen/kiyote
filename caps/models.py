from django.db import models


class Caps(models.Model):
    def __str__(self):
        return 'I am a cap'


class DayCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    day = models.DateField()
    limit = models.IntegerField()


class MonthCap(models.Model):
    parent = models.ForeignKey(Caps, on_delete=models.CASCADE)
    month = models.DateField()
    limit = models.IntegerField()

