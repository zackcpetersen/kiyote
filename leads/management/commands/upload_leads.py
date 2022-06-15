import csv

from django.core.management.base import BaseCommand
from django_tenants.utils import get_tenant_model, tenant_context

from clients.models import Client
from leads.models import Lead
from partners.models import PartnerContract, Campaign


class Command(BaseCommand):
    help = 'Uploads lead export into database as lead models'

    def __init__(self, *args, **kwargs):
        super(Command, self).__init__(*args, **kwargs)
        self.name = 'Imported Leads'
        self.headers = ['email', 'first_name', 'last_name', 'gender', 'education_level', 'area_of_interest', 'phone',
                        'address', 'city', 'postal_code', 'state', 'created_at']
        self.bulk_create_list = []
        self.client = Client.objects.none()
        self.partner_contract = PartnerContract.objects.none()
        self.campaign = Campaign.objects.none()

    def handle(self, *args, **options):
        tenant = get_tenant_model().objects.get(schema_name='kiyote')
        with tenant_context(tenant):
            if not Client.objects.filter(name=self.name).exists() and not PartnerContract.objects.filter(
                    name=self.name).exists() and not Campaign.objects.filter(name=self.name).exists():
                self.client = self.create_client()
                self.partner_contract = self.create_partner_contract()
                self.campaign = self.create_campaign()

                with open('kiyote/lead_emails.csv') as import_file:
                    lead_reader = csv.reader(import_file)
                    for row in lead_reader:
                        self.bulk_create_list.append(Lead(
                            created_at=row[self.headers.index('created_at')],
                            campaign=self.campaign,
                            data={'lead_data': {
                                'email': row[self.headers.index('email')],
                                'first_name': row[self.headers.index('first_name')],
                                'last_name': row[self.headers.index('last_name')],
                                'gender': row[self.headers.index('gender')],
                                'education_level': row[self.headers.index('education_level')],
                                'area_of_interest': row[self.headers.index('area_of_interest')],
                                'phone': row[self.headers.index('phone')],
                                'address': row[self.headers.index('address')],
                                'city': row[self.headers.index('city')],
                                'postal_code': row[self.headers.index('postal_code')],
                                'state': row[self.headers.index('state')],
                            }}))

                Lead.objects.bulk_create(self.bulk_create_list)
                self.stdout.write(self.style.SUCCESS('Successfully imported leads'))
            else:
                self.stdout.write(self.style.ERROR(
                    f'One or more of Client, Partner Contract, or Campaign has already been created for "{self.name}"'))

    def create_client(self):
        return Client.objects.create(name=self.name)

    def create_partner_contract(self):
        return PartnerContract.objects.create(client=self.client, name=self.name)

    def create_campaign(self):
        return Campaign.objects.create(contract=self.partner_contract, name=self.name)
