from django.db import models
from django_tenants.models import TenantMixin, DomainMixin

from accounts.mixins import UserChangeLogMixin
from neutron.mixins import TimestampMixin


class Organization(TimestampMixin, UserChangeLogMixin, TenantMixin):
    name = models.CharField(
        max_length=255, blank=False, db_index=True,
        verbose_name="Organization Name")
    slug = models.SlugField(db_index=True)

    def __str__(self):
        return 'Organization: {}'.format(self.name)


class Domain(DomainMixin):
    # TODO may want to add attr to frontend url for redirects like Xero
    #  frontend_url = models.URLField(blank=True, null=True)
    def __str__(self):
        return '{}, Primary: {}'.format(self.domain, self.is_primary)
