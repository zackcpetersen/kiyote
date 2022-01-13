from django.db import models

from accounts.mixins import UserChangeLogMixin
from neutron.mixins import TimestampMixin, DeletionProtectionMixin


class Client(TimestampMixin, DeletionProtectionMixin, UserChangeLogMixin, models.Model):
    name = models.CharField(
        max_length=255, blank=False, db_index=True,
        verbose_name="Client Name")
    slug = models.SlugField(db_index=True, unique=True)

    def __str__(self):
        return 'Client: {}'.format(self.name)
