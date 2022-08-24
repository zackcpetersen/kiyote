from django.contrib import admin

from django_tenants.admin import TenantAdminMixin

from organizations.models import Organization, Domain


class OrganizationAdmin(TenantAdminMixin, admin.ModelAdmin):
    pass


class DomainAdmin(TenantAdminMixin, admin.ModelAdmin):
    pass


admin.site.register(Organization, OrganizationAdmin)
admin.site.register(Domain, DomainAdmin)
