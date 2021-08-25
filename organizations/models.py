from django.db import models
from django_tenants.models import TenantMixin, DomainMixin

from neutron.mixins import TimestampMixin


class Organization(TimestampMixin, TenantMixin):
    name = models.CharField(
        max_length=255, blank=False, db_index=True,
        verbose_name="Organization Name")
    slug = models.SlugField(db_index=True)

    def __str__(self):
        return 'Organization: {}'.format(self.name)


class Domain(DomainMixin):
    pass


class Portal(TimestampMixin, TenantMixin):
    name = models.CharField(max_length=255)
    base_url = models.URLField(max_length=200)
    organization = models.ForeignKey(
        Organization, on_delete=models.CASCADE,
        related_name='portals'
    )

    def __str__(self):
        return 'Portal: {}'.format(self.name)

    def url(self, offer_id):
        return '{}{}'.format(self.base_url, offer_id)
