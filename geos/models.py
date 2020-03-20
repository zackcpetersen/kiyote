from django.db import models

from mptt.models import MPTTModel, TreeForeignKey

from locations import constants


class Location(MPTTModel):
    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')

    name = models.CharField(max_length=255)
    code = models.CharField(max_length=255)
    scope = models.CharField(max_length=25, choices=constants.SCOPE_CHOICES)
