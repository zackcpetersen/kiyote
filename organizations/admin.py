from django.contrib import admin

from django_tenants.admin import TenantAdminMixin

from organizations.models import Organization, Portal


class OrganizationAdmin(TenantAdminMixin, admin.ModelAdmin):
    pass


admin.site.register(Organization, OrganizationAdmin)
admin.site.register(Portal, OrganizationAdmin)
