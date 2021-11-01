from datetime import datetime
import pytz

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from billing.models import Receivable, Payable, InvoiceBaseModel
from buyers.models import BuyerContract, OfferContract, Offer
from clients.models import Client
from contracts.constants import VERTICAL_EDUCATION
from contracts.models import Vertical
from leads.models import Lead
from partners.models import PartnerContract, Campaign, PricingTier, PricingTierGroup
from products.models.core_models import Brand, Product, ProductGroup


class BillingTests(TenantTestCase):
    def setUp(self):
        # Create Leads/Clients/Contracts
        self.client = Client.objects.create(
            name='Billing Client', slug='billing'
        )

        self.vertical = Vertical.objects.create(name=VERTICAL_EDUCATION)

        self.buyer_contract = BuyerContract.objects.create(
            client=self.client,
            name='Xero Buyer',
            rpl=10.0,
            vertical=self.vertical,
            billing_id='buyer_bill'
        )

        # Create pricing tiers
        self.tier_group = PricingTierGroup.objects.create(name='My Prices')
        PricingTier.objects.create(
            pricing_tier_group=self.tier_group,
            lower_bound=0.0,
            upper_bound=9.99,
            payout=2.5
        )

        # Create Product
        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')
        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, created_at=datetime.now(),
            updated_at=datetime.now())
        self.product = Product.objects.create(name='Quarantine Muscle Egg',
                                              short_description='testing',
                                              product_group=self.product_group)

        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Billing Offer Contract',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id}
        )
        self.offer = Offer.objects.get(name=self.offer_contract.name)

        self.partner_contract = PartnerContract.objects.create(
            client=self.client,
            name='Xero Partner',
            pricing_tier_group=self.tier_group,
            billing_id='partner_bill'
        )

        self.campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='Billing Campaign',
            code='bill-campaign')

        self.lead = Lead.objects.create(
            campaign=self.campaign,
            offer=self.offer,
            revenue=10,
            payout=5,
            margin=5,
            data={'email': 'test@gmail.com'},
            sold_at=datetime.now(tz=pytz.UTC)
        )

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        # Urls Being Tested
        self.client_billing_buyer_url = '/api/billing/buyer-clients/'
        self.client_billing_partner_url = '/api/billing/partner-clients/'
        self.buyer_billing_url = '/api/billing/buyer-contracts/'
        self.partner_billing_url = '/api/billing/partner-contracts/'
        self.campaign_billing_url = '/api/billing/campaigns/'
        self.offer_contract_url = '/api/billing/offer-contracts/'
        self.partner_draft_url = '/api/billing/partner-contracts/create-drafts-payable/'
        self.buyer_draft_url = '/api/billing/buyer-contracts/create-drafts-receivable/'

    def test_client_billing(self):
        buyer_response = self.c.get(self.client_billing_buyer_url).json()
        partner_response = self.c.get(self.client_billing_partner_url).json()
        expected_response = {
            'totals':
                {'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                 'returned_count': None},
            'leads': [],
            'ancestors': None,
            'clients': [
                {
                    'lead_count': 1,
                    'sold_count': 1,
                    'revenue': self.lead.revenue,
                    'rejected_count': None,
                    'returned_count': None,
                    'name': self.client.name,
                    'id': self.client.id,
                    'slug': self.client.slug
                }]
        }
        self.assertTrue(buyer_response == expected_response and partner_response == expected_response)

    def test_contract_billing(self):
        client_params = {'client': self.client.id}
        buyer_response = self.c.get(self.buyer_billing_url, client_params).json()
        expected_response = {
            'totals':
                {'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                 'returned_count': None},
            'leads': [],
            'ancestors': None,
            'client': {'id': self.client.id, 'name': self.client.name, 'slug': self.client.slug},
            'contracts': [
                {
                    'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                    'returned_count': None,
                    'name': self.buyer_contract.name, 'id': self.buyer_contract.id, 'parent': None,
                    'descendant_contract_data': None
                }],
            'invoices': []
        }
        self.assertEqual(buyer_response, expected_response)

        # Switch the Expected Contract Response for Partner but reuse the expected_response object
        partner_response = self.c.get(self.partner_billing_url, client_params).json()
        expected_response['contracts'].pop()
        expected_response['contracts'].append(
            {
                'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                'returned_count': None,
                'name': self.partner_contract.name, 'id': self.partner_contract.id, 'parent': None,
                'descendant_contract_data': None
            }
        )
        self.assertEqual(partner_response, expected_response)

    def test_campaign_and_offer_contract_billing(self):
        campaign_params = {'partner_contract': self.partner_contract.id}
        campaign_response = self.c.get(self.campaign_billing_url, campaign_params).json()
        expected_response = {
            "totals": {
                "lead_count": 1,
                "sold_count": 1,
                "revenue": self.lead.revenue,
                "rejected_count": None,
                "returned_count": None
            },
            "leads": [],
            "ancestors": [],
            "contract": {
                "id": self.partner_contract.id,
                "name": self.partner_contract.name,
                "parent": None
            },
            "descendants": None,
            "campaigns": [
                {
                    "lead_count": 1,
                    "sold_count": 1,
                    "revenue": self.lead.revenue,
                    "rejected_count": None,
                    "returned_count": None,
                    "name": self.campaign.name,
                    "id": self.campaign.id,
                    "contract": {
                        "id": self.partner_contract.id,
                        "name": self.partner_contract.name
                    }
                }
            ]
        }
        self.assertEqual(campaign_response, expected_response)

        offer_contract_params = {'buyer_contract': self.buyer_contract.id}
        offer_contract_response = self.c.get(self.offer_contract_url, offer_contract_params).json()
        # Switching out some of the expected Response for offer_contracts
        del expected_response['campaigns']
        expected_response['contract'] = {
            "id": self.buyer_contract.id,
            "name": self.buyer_contract.name,
            "parent": None
        }
        expected_response['offer_contracts'] = [
            {
                "lead_count": 1,
                "sold_count": 1,
                "revenue": self.lead.revenue,
                "rejected_count": None,
                "returned_count": None,
                "name": self.offer_contract.name,
                "id": self.offer_contract.id,
                "parent": {
                    "id": self.buyer_contract.id,
                    "name": self.buyer_contract.name
                },
                "descendant_contract_data": None
            }
        ]
        self.assertEqual(expected_response, offer_contract_response)

    def test_partner_draft_creation(self):
        partner_draft_params = {'contracts': self.partner_contract.id}
        partner_draft_response = self.c.get(self.partner_draft_url, partner_draft_params).json()
        expected_invoice = Payable.objects.filter(billing_id='partner_bill').values().first()
        expected_response = {
            'totals': {'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                       'returned_count': None},
            'leads': [], 'ancestors': None,
            'contracts': [
                {
                    'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                    'returned_count': None,
                    'name': self.partner_contract.name, 'id': self.partner_contract.id, 'parent': None,
                    'descendant_contract_data': None
                }
            ],
            'invoices': [
                {
                    'id': expected_invoice['id'],
                    'created_at': expected_invoice['created_at'].isoformat().replace("+00:00", "Z"),
                    'updated_at': expected_invoice['updated_at'].isoformat().replace("+00:00", "Z"),
                    'billing_id': expected_invoice['billing_id'],
                    'amount': str(expected_invoice['amount']),
                    'is_draft': expected_invoice['is_draft'],
                    'status': expected_invoice['status'],
                    'billing_month': expected_invoice['billing_month'].isoformat().replace("+00:00", "Z"),
                    'generator': expected_invoice['generator_id'],
                    'contracts': [self.partner_contract.id]
                }
            ]
        }
        self.assertEqual(expected_response, partner_draft_response)

    def test_buyer_draft_creation(self):
        buyer_draft_params = {'contracts': self.buyer_contract.id}
        buyer_draft_response = self.c.get(self.buyer_draft_url, buyer_draft_params).json()
        expected_invoice = Receivable.objects.filter(billing_id='buyer_bill').values().first()
        expected_response = {
            'totals': {'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                       'returned_count': None},
            'leads': [], 'ancestors': None,
            'contracts': [
                {
                    'lead_count': 1, 'sold_count': 1, 'revenue': self.lead.revenue, 'rejected_count': None,
                    'returned_count': None,
                    'name': self.buyer_contract.name, 'id': self.buyer_contract.id, 'parent': None,
                    'descendant_contract_data': None
                }
            ],
            'invoices': [
                {
                    'id': expected_invoice['id'],
                    'created_at': expected_invoice['created_at'].isoformat().replace("+00:00", "Z"),
                    'updated_at': expected_invoice['updated_at'].isoformat().replace("+00:00", "Z"),
                    'billing_id': expected_invoice['billing_id'],
                    'amount': str(expected_invoice['amount']),
                    'is_draft': expected_invoice['is_draft'],
                    'status': expected_invoice['status'],
                    'billing_month': expected_invoice['billing_month'].isoformat().replace("+00:00", "Z"),
                    'generator': expected_invoice['generator_id'],
                    'contracts': [self.buyer_contract.id]
                }
            ]
        }
        self.assertEqual(expected_response, buyer_draft_response)





