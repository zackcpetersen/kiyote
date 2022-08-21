from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from organizations.models import Domain, Organization


class Command(BaseCommand):
    help = 'Creates Organization and Domains for Django and Public Tenants'

    def handle(self, *args, **kwargs):
        # if not Organization.objects.filter(schema_name='public').exists():
        #     self.create_public_schema()
        # else:
        #     self.stdout.write(self.style.ERROR(
        #         'Public organization exists, skipping creation'))
        
        # if not Organization.objects.filter(schema_name='kiyote').exists():
        self.create_kiyote_schema()
        # else:
        #     self.stdout.write(self.style.ERROR(
        #         'kiyote organization exists, skipping creation'))

    def create_kiyote_schema(self):
        kiyote_org = Organization.objects.filter(schema_name='kiyote')
        if kiyote_org.exists():
            kiyote_org.delete()
        org = Organization.objects.get(schema_name='neutron')
        org.name = 'kiyote'
        org.schema_name = 'kiyote'
        org.slug = 'kiyote'
        org.save()
        # kiyote_org = Organization.objects.create(name='kiyote', slug='kiyote', schema_name='kiyote')
        if settings.ENV == settings.ENV_DEVELOPMENT:
            Domain.objects.create(
                domain='127.0.0.1', tenant=org, is_primary=True)
            Domain.objects.create(
                domain='localhost', tenant=org)
            Domain.objects.create(
                domain='0.0.0.0', tenant=org)
        elif settings.ENV == settings.ENV_STAGING:
            Domain.objects.create(
                domain='staging-backend.kiyote.com',
                tenant=org, is_primary=True)
        else:
            Domain.objects.get_or_create(domain='backend.kiyote.com', tenant=org, is_primary=True)
        self.stdout.write(self.style.SUCCESS(
            'Successfully created new Org and Domain for kiyote tenant'))

    # def create_public_schema(self):
    #     if settings.ENV == settings.ENV_PRODUCTION:
    #         public_org = Organization.objects.create(name='public', slug='public', schema_name='public')
    #         # TODO what domain do we want for public tenant?
    #         Domain.objects.create(
    #             domain='0.0.0.0', tenant=public_org, is_primary=True)
    #         self.stdout.write(self.style.SUCCESS(
    #             'Successfully created new Org and domain for public tenant'))
