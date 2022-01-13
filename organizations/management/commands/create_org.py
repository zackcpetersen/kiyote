from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from organizations.models import Domain, Organization


class Command(BaseCommand):
    help = 'Creates Organization for Django Tenant'

    def handle(self, *args, **kwargs):
        if not Organization.objects.exists():
            org = Organization.objects.create(
                name='neutron', slug='neutron', schema_name='neutron')
            if settings.DEBUG:
                Domain.objects.create(
                    domain='127.0.0.1', tenant=org, is_primary=True)
                Domain.objects.create(
                    domain='localhost', tenant=org)
            else:
                Domain.objects.create(
                    domain='protonv2backend.neutroninteractive.com',
                    tenant=org, is_primary=True)

            self.stdout.write(self.style.SUCCESS(
                'Successfully created new Org and Domain for tenant neutron'))
