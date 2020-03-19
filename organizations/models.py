from django.db import models

from django_tenants.models import TenantMixin, DomainMixin


class Organization(TenantMixin):
    name = models.CharField(
        max_length=255, blank=False, db_index=True,
        verbose_name="Organization Name")
    slug = models.SlugField(db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Organization: {}'.format(self.name)


class Domain(DomainMixin):
    pass
