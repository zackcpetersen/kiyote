import datetime
import string

from random import choices, seed, randint

from django.core.management.base import BaseCommand, CommandError

from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from leads.models import Lead
from partners.models import Campaign, PartnerContract
from products.models.core_models import Brand, Product
from products.models.education_models import Campus


class Command(BaseCommand):
    help = 'Create leads in bulk'

    def __init__(self, *args, **kwargs):
        super(Command, self).__init__(*args, **kwargs)
        self.buyer_client = None
        self.partner_client = None
        self.buyer_contract = None
        self.partner_contract = None
        self.campaign_main = None
        self.campaign_secondary = None
        self.offer_contract_main = None
        self.offer_contract_secondary = None
        self.product_main = None
        self.product_secondary = None
        self.campus_main = None
        self.campus_secondary = None
        self.brand_main = None
        self.brand_secondary = None
        self.start_date = datetime.date(2021, 1, 1)
        self.end_date = datetime.date(2021, 2, 23)
        seed(1)

    def handle(self, *args, **options):
        # TODO need to set this up to work with the 'neutron' tenant
        #  - see neutron/tasks.py for tenant example
        self.create_partner()
        self.create_buyer()
        self.create_leads()

        self.stdout.write(self.style.SUCCESS('Successfully created leads'))

    def create_partner(self):
        self.partner_client = Client.objects.create(name='Education Dynamics', slug='education_dynamics')
        self.partner_contract = PartnerContract.objects.create(client=self.partner_client,
                                                               name='Education Dynamics Web', status='active')
        self.campaign_main = Campaign.objects.create(contract=self.partner_contract, code='EDY-1ATQT7ZUF7',
                                                     name='Web - Primary')
        self.campaign_secondary = Campaign.objects.create(contract=self.partner_contract, code='EDY-2ERADPO82E',
                                                          name='Web - Secondary')

    def create_buyer(self):
        self.buyer_client = Client.objects.create(name='IEC', slug='iec')
        self.buyer_contract = BuyerContract.objects.create(client=self.buyer_client, name='UEI', rpl=10,
                                                           status='active')
        self.brand_main = Brand.objects.create(name='UEI College')
        self.campus_main = Campus.objects.create(name='Bakersfield', vertical='education', phone_number='4804206969',
                                                 brand=self.brand_main)
        self.product_main = Product.objects.create(name='Medical Assistant', product_group=self.campus_main)
        self.offer_contract_main = OfferContract.objects.create(client=self.buyer_client, name='Bakersfield',
                                                                status='active',
                                                                offer_data={'product_id': self.product_main.pk},
                                                                parent=self.buyer_contract)

        self.brand_secondary = Brand.objects.create(name='Florida Career College')
        self.campus_secondary = Campus.objects.create(name='Boynton Beach', vertical='education',
                                                      phone_number='4804206969', brand=self.brand_secondary)
        self.product_secondary = Product.objects.create(name='Business Office Administration (DP)',
                                                        product_group=self.campus_secondary)
        self.offer_contract_secondary = OfferContract.objects.create(client=self.buyer_client, name='Boynton Beach',
                                                                     status='active',
                                                                     offer_data={
                                                                         'product_id': self.product_secondary.pk},
                                                                     parent=self.buyer_contract)

    def create_leads(self):
        for campaign in [self.campaign_main, self.campaign_secondary]:
            for offer_contract in [self.offer_contract_main, self.offer_contract_secondary]:
                for day in self.date_range(self.start_date, self.end_date):
                    for _ in range(50):
                        email = ''.join(choices(string.ascii_letters + string.digits, k=10)) + '@gmail.com'
                        revenue = randint(20, 50)
                        payout = randint(10, 15)
                        margin = revenue - payout
                        lead = Lead.objects.create(
                            revenue=revenue,
                            payout=payout,
                            margin=margin,
                            data={'email': email},
                            campaign=campaign,
                            offer=offer_contract.offer,
                            sold_at=day)
                        lead.created_at = day
                        lead.save()

    @staticmethod
    def date_range(start, end):
        for n in range(int((end - start).days)):
            yield start + datetime.timedelta(n)
