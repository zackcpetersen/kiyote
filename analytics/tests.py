import csv
import datetime
import pytz
import string

from django.db.models import Q, Sum
from random import choices, choice, seed, randint

from accounts.models import User
from analytics.api import serializers as analytics_serializers
from buyers.models import BuyerContract, OfferContract
from clients.models import Client
from contracts import constants as contract_constants
from contracts.models import Vertical
from integrations.models import ApiIntegrationContract
from leads.models import Lead
from neutron.utils import csv_parse_to_dict
from partners.models import Campaign, PartnerContract
from products.models.core_models import Brand, Product
from products.models.education_models import Campus

from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient


class AnalyticsTests(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None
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
        self.start_date = datetime.datetime.now(tz=pytz.UTC) - datetime.timedelta(days=5)
        self.date_start = self.start_date.strftime('%Y-%m-%d')
        self.end_date = datetime.datetime.now(tz=pytz.UTC)
        seed(1)

        self.create_partner()
        self.create_buyer()
        self.create_integration()
        self.create_leads()

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        self.partner_client_url = '/api/analytics/partner-clients/'
        self.buyer_client_url = '/api/analytics/buyer-clients/'
        self.integration_client_url = '/api/analytics/integration-clients/'

        self.partner_contract_url = '/api/analytics/partner-contracts/'
        self.buyer_contract_url = '/api/analytics/buyer-contracts/'
        self.integration_contract_url = '/api/analytics/integration-contracts/'

        self.campaign_url = '/api/analytics/campaigns/'
        self.offer_contract_url = '/api/analytics/offer-contracts/'
        self.leads_url = '/api/analytics/leads/'
        self.lead_search_url = '/api/analytics/lead-search/'

        self.dashboard_partner_url = '/api/dashboard/partner-contracts/'
        self.dashboard_buyer_url = '/api/dashboard/buyer-contracts/'
        self.dashboard_integration_url = '/api/dashboard/integration-contracts/'

        self.expected_dashboard_totals = {
            'lead_count': 245,
            'sold_count': 245,
            'revenue': 1085,
            'margin': 810,
            'payout': 75,
            'scrub_rate': '0.00',
            'margin_percent': '0.75',
        }

    def test_dashboard_partner_endpoint(self):
        partner_data = {'start_date': self.date_start}
        dashboard_partner_response = self.analytics_endpoint(self.dashboard_partner_url, partner_data).json()
        descendant_lead_filter = Lead.objects.filter(
            campaign__contract__in=self.partner_contract.get_descendants(include_self=True))
        expected_descendant_lead_count = descendant_lead_filter.count()
        expected_descendant_sold_count = descendant_lead_filter.filter(sold_at__isnull=False).count()
        expected_descendant_revenue = descendant_lead_filter.filter(revenue__isnull=False).aggregate(
            Sum('revenue', distinct=True)).get('revenue__sum')
        expected_descendant_margin = descendant_lead_filter.filter(margin__isnull=False).aggregate(
            Sum('margin', distinct=True)).get('margin__sum')
        expected_descendant_payout = descendant_lead_filter.filter(payout__isnull=False).aggregate(
            Sum('payout', distinct=True)).get('payout__sum')
        expected_partner_contract = {
            'lead_count': 35,
            'sold_count': 35,
            'revenue': 809,
            'margin': 483,
            'payout': 75,
            'scrub_rate': '0.00',
            'margin_percent': '0.60',
            'name': 'Education Dynamics',
            'id': self.partner_contract.id,
            'parent': None,
            'campaign_count': 1,
            'descendant_contract_data': {
                'lead_count': expected_descendant_lead_count,
                'sold_count': expected_descendant_sold_count,
                'revenue': round(expected_descendant_revenue),
                'margin': round(expected_descendant_margin),
                'payout': round(expected_descendant_payout),
                'scrub_rate': format((expected_descendant_lead_count - expected_descendant_sold_count
                                      ) / expected_descendant_lead_count * 100, '.2f'),
                'margin_percent': format(expected_descendant_margin / expected_descendant_revenue, '.2f'),
            },
            'client_data': {'id': self.partner_client.id, 'name': 'Education Dynamics',
                            'slug': 'education_dynamics'},
            'caps': {'id': self.partner_contract.caps.id, 'month_caps': [], 'day_caps': []},
        }
        # Check total, client, first contract, and contract length
        self.assertEqual(dashboard_partner_response.get('totals'), self.expected_dashboard_totals)
        self.assertEqual(dashboard_partner_response.get('clients')[0]['id'], self.partner_client.id)
        self.assertEqual(dashboard_partner_response.get('contracts')[0], expected_partner_contract)
        self.assertEqual(len(dashboard_partner_response.get('contracts')), 6)

    def test_dashboard_buyer_endpoint(self):
        buyer_data = {'start_date': self.date_start}
        dashboard_buyer_response = self.analytics_endpoint(self.dashboard_buyer_url, buyer_data).json()
        descendant_lead_filter = Lead.objects.filter(
            offer__contract__parent__in=self.buyer_contract.get_descendants(include_self=True))
        expected_descendant_lead_count = descendant_lead_filter.count()
        expected_descendant_sold_count = descendant_lead_filter.filter(sold_at__isnull=False).count()
        expected_descendant_revenue = descendant_lead_filter.filter(revenue__isnull=False).aggregate(
            Sum('revenue', distinct=True)).get('revenue__sum')
        expected_descendant_margin = descendant_lead_filter.filter(margin__isnull=False).aggregate(
            Sum('margin', distinct=True)).get('margin__sum')
        expected_descendant_payout = descendant_lead_filter.filter(payout__isnull=False).aggregate(
            Sum('payout', distinct=True)).get('payout__sum')
        expected_buyer_contract = {
            'lead_count': 35,
            'sold_count': 35,
            'revenue': 719,
            'margin': 564,
            'payout': 75,
            'scrub_rate': '0.00',
            'margin_percent': '0.78',
            'name': 'UEI',
            'id': self.buyer_contract.id,
            'parent': None,
            'offer_contract_count': 1,
            'descendant_contract_data': {
                'lead_count': expected_descendant_lead_count,
                'sold_count': expected_descendant_sold_count,
                'revenue': round(expected_descendant_revenue),
                'margin': round(expected_descendant_margin),
                'payout': round(expected_descendant_payout),
                'scrub_rate': format((expected_descendant_lead_count - expected_descendant_sold_count
                                      ) / expected_descendant_lead_count * 100, '.2f'),
                'margin_percent': format(expected_descendant_margin / expected_descendant_revenue, '.2f'),
            },
            'client_data': {'id': self.buyer_client.id, 'name': 'IEC', 'slug': 'iec'},
            'caps': {'id': self.buyer_contract.caps.id, 'month_caps': [], 'day_caps': []},
        }
        # Check total, client, first contract, and contract length
        self.assertEqual(dashboard_buyer_response.get('totals'), self.expected_dashboard_totals)
        self.assertEqual(dashboard_buyer_response.get('clients')[0]['id'], self.buyer_client.id)
        self.assertEqual(dashboard_buyer_response.get('contracts')[0], expected_buyer_contract)
        self.assertEqual(len(dashboard_buyer_response.get('contracts')), 6)

    def test_dashboard_integration_endpoint(self):
        integration_data = {'start_date': self.date_start}
        dashboard_integration_response = self.analytics_endpoint(self.dashboard_integration_url, integration_data)
        expected_dashboard_integration_response = {'totals': {
            'lead_count': 1,
            'sold_count': None,
            'revenue': None,
            'margin': None,
            'payout': None,
            'scrub_rate': None,
            'margin_percent': None,
        }, 'clients': [
            {'lead_count': 1, 'sold_count': None, 'revenue': None, 'margin': None, 'payout': None, 'scrub_rate': None,
             'margin_percent': None, 'name': 'ApiContract', 'id': self.integration_client.id, 'slug': 'api'}
        ], 'contracts': [
            {'lead_count': 1, 'sold_count': None, 'revenue': None, 'margin': None, 'payout': None, 'scrub_rate': None,
             'margin_percent': None, 'name': 'Integration Contract Main', 'id': self.integration_contract.id,
             'parent': None,
             'descendant_contract_data': None,
             'client_data': {'id': self.integration_client.id, 'name': 'ApiContract', 'slug': 'api'},
             'caps': {'id': self.integration_contract.caps.id, 'month_caps': [], 'day_caps': []}}
        ]}
        self.assertEqual(dashboard_integration_response.json(), expected_dashboard_integration_response)

    def test_partner_client_endpoint(self):
        partner_client_data = {'start_date': self.date_start}
        partner_contract_response = self.analytics_endpoint(self.partner_client_url, partner_client_data)

        traversal = 'campaign__contract__client'
        lead_count, sold_count = self.lead_counts(traversal, self.partner_client)

        self.assertEqual(partner_contract_response.json()['totals']['lead_count'], lead_count)
        self.assertEqual(partner_contract_response.json()['totals']['sold_count'], sold_count)
        self.assertEqual(partner_contract_response.json()['clients'][0]['id'], self.partner_client.id)

    def test_buyer_client_endpoint(self):
        buyer_client_data = {'start_date': self.date_start}
        buyer_contract_response = self.analytics_endpoint(self.buyer_client_url, buyer_client_data)

        traversal = 'offer__contract__parent__client'
        lead_count, sold_count = self.lead_counts(traversal, self.buyer_client)

        self.assertEqual(buyer_contract_response.json()['totals']['lead_count'], lead_count)
        self.assertEqual(buyer_contract_response.json()['totals']['sold_count'], sold_count)
        self.assertEqual(buyer_contract_response.json()['clients'][0]['id'], self.buyer_client.id)

    def test_integration_client_endpoint(self):
        integration_client_data = {'start_date': self.date_start}
        integration_contract_response = self.analytics_endpoint(self.integration_client_url,
                                                                integration_client_data).json()

        traversal = 'api_contract__client'
        lead_count, sold_count = self.lead_counts(traversal, self.integration_client)

        self.assertEqual(integration_contract_response['totals']['lead_count'], lead_count)
        self.assertEqual(integration_contract_response['totals']['sold_count'], sold_count)
        self.assertEqual(integration_contract_response['clients'][0]['id'], self.integration_client.id)

    def test_partner_contract_endpoint(self):
        partner_data = {'start_date': self.date_start, 'client': self.partner_client.id}
        partner_contract_response = self.analytics_endpoint(self.partner_contract_url, partner_data)

        traversal = 'campaign__contract__client'
        lead_count, sold_count = self.lead_counts(traversal, self.partner_client)

        self.assertEqual(partner_contract_response.json()['totals']['lead_count'], lead_count)
        self.assertEqual(partner_contract_response.json()['totals']['sold_count'], sold_count)

        client_data = analytics_serializers.AnalyticsIdNameSlugSerializer(self.partner_client).data
        self.assertEqual(partner_contract_response.json()['client'], client_data)

        contracts_count = PartnerContract.objects.filter(client=self.partner_client).count()
        self.assertEqual(len(partner_contract_response.json()['contracts']), contracts_count)

        for contract in partner_contract_response.json()['contracts']:
            lead_count = contract['lead_count']
            leads = Lead.objects.filter(campaign__contract=contract['id']).count()
            leads = leads if leads else None
            self.assertEqual(lead_count, leads)

    def test_buyer_contract_endpoint(self):
        buyer_data = {'start_date': self.date_start, 'client': self.buyer_client.id}
        buyer_contract_response = self.analytics_endpoint(self.buyer_contract_url, buyer_data)

        traversal = 'offer__contract__parent__client'
        lead_count, sold_count = self.lead_counts(traversal, self.buyer_client)

        self.assertEqual(buyer_contract_response.json()['totals']['lead_count'], lead_count)
        self.assertEqual(buyer_contract_response.json()['totals']['sold_count'], sold_count)

        client_data = analytics_serializers.AnalyticsIdNameSlugSerializer(self.buyer_client).data
        self.assertEqual(buyer_contract_response.json()['client'], client_data)

        contracts_count = BuyerContract.objects.filter(client=self.buyer_client).count()
        self.assertEqual(len(buyer_contract_response.json()['contracts']), contracts_count)

        for contract in buyer_contract_response.json()['contracts']:
            lead_count = contract['lead_count']
            leads = Lead.objects.filter(offer__contract__parent=contract['id']).count()
            leads = leads if leads else None
            self.assertEqual(lead_count, leads)

    def test_integration_contract_endpoint(self):
        integration_data = {'start_date': self.date_start, 'client': self.integration_client.id}
        integration_response = self.analytics_endpoint(self.integration_contract_url, integration_data).json()

        traversal = 'api_contract__client'
        lead_count, sold_count = self.lead_counts(traversal, self.integration_client)

        self.assertEqual(integration_response['totals']['lead_count'], lead_count)
        self.assertEqual(integration_response['totals']['sold_count'], sold_count)

        client_data = analytics_serializers.AnalyticsIdNameSlugSerializer(self.integration_client).data
        self.assertEqual(integration_response['client'], client_data)

        contracts_count = ApiIntegrationContract.objects.filter(client=self.integration_client).count()
        self.assertEqual(len(integration_response['contracts']), contracts_count)

        for contract in integration_response['contracts']:
            lead_count = contract['lead_count']
            leads = Lead.objects.filter(api_contract=contract['id']).count()
            leads = leads if leads else None
            self.assertEqual(lead_count, leads)

    def test_campaign_endpoint(self):
        campaign_data = {'start_date': self.date_start, 'partner_contract': self.partner_contract.id}
        campaign_response = self.analytics_endpoint(self.campaign_url, campaign_data)

        desc_contracts = self.partner_contract.get_descendants(include_self=True)
        traversal = 'campaign__contract__in'
        lead_count, sold_count = self.lead_counts(traversal, desc_contracts)

        self.assertEqual(campaign_response.json()['totals']['lead_count'], lead_count)
        self.assertEqual(campaign_response.json()['totals']['sold_count'], sold_count)

        contract_data = analytics_serializers.AnalyticsIdNameParentSerializer(self.partner_contract).data
        self.assertEqual(campaign_response.json()['contract'], contract_data)

        descendant_count = desc_contracts.count()
        self.assertEqual(len(campaign_response.json()['descendants']), descendant_count)

        for campaign in campaign_response.json()['campaigns']:
            lead_count = campaign['lead_count']
            leads = Lead.objects.filter(campaign=campaign['id']).count()
            leads = leads if leads else None
            self.assertEqual(lead_count, leads)

    def test_offer_contract_endpoint(self):
        offer_contract_data = {'start_date': self.date_start, 'buyer_contract': self.buyer_contract.id}
        offer_contract_response = self.analytics_endpoint(self.offer_contract_url, offer_contract_data)

        desc_contracts = self.buyer_contract.get_descendants(include_self=True)
        traversal = 'offer__contract__parent__in'
        lead_count, sold_count = self.lead_counts(traversal, desc_contracts)

        self.assertEqual(offer_contract_response.json()['totals']['lead_count'], lead_count)
        self.assertEqual(offer_contract_response.json()['totals']['sold_count'], sold_count)

        contract_data = analytics_serializers.AnalyticsIdNameParentSerializer(self.buyer_contract).data
        self.assertEqual(offer_contract_response.json()['contract'], contract_data)

        descendant_count = desc_contracts.count()
        self.assertEqual(len(offer_contract_response.json()['descendants']), descendant_count)

        for offer_contract in offer_contract_response.json()['offer_contracts']:
            lead_count = offer_contract['lead_count']
            leads = Lead.objects.filter(offer__contract=offer_contract['id']).count()
            leads = leads if leads else None
            self.assertEqual(lead_count, leads)

    def test_leads_campaign_endpoint(self):
        lead_data = {'start_date': self.date_start, 'campaign': self.campaign_contract.id}
        lead_resp = self.analytics_endpoint(self.leads_url, lead_data)

        traversal = 'campaign'
        lead_count, sold_count = self.lead_counts(traversal, self.campaign_contract)

        self.assertEqual(lead_resp.json()['totals']['lead_count'], lead_count)
        self.assertEqual(lead_resp.json()['totals']['sold_count'], sold_count)

        campaign_data = analytics_serializers.AnalyticsCampaignCodeSerializer(self.campaign_contract).data
        self.assertEqual(lead_resp.json()['campaign'], campaign_data)

        contract_data = analytics_serializers.AnalyticsIdNameParentSerializer(self.campaign_contract.contract).data
        self.assertEqual(lead_resp.json()['contract'], contract_data)

        ancestor_data = analytics_serializers.AnalyticsIdNameSerializer(
            self.campaign_contract.contract.get_ancestors(include_self=True), many=True).data
        self.assertEqual(lead_resp.json()['ancestors'], ancestor_data)

    def test_lead_offer_contract_endpoint(self):
        lead_data = {'start_date': self.date_start, 'offer_contract': self.offer_contract_main.id}
        lead_resp = self.analytics_endpoint(self.leads_url, lead_data)

        traversal = 'offer__contract'
        lead_count, sold_count = self.lead_counts(traversal, self.offer_contract_main)

        self.assertEqual(lead_resp.json()['totals']['lead_count'], lead_count)
        self.assertEqual(lead_resp.json()['totals']['sold_count'], sold_count)

        offer_contract = analytics_serializers.AnalyticsIdNameSerializer(self.offer_contract_main).data
        self.assertEqual(lead_resp.json()['offer_contract'], offer_contract)

        contract_data = analytics_serializers.AnalyticsIdNameParentSerializer(self.offer_contract_main.parent).data
        self.assertEqual(lead_resp.json()['contract'], contract_data)

        ancestor_data = analytics_serializers.AnalyticsIdNameSerializer(
            self.offer_contract_main.parent.get_ancestors(include_self=True), many=True).data
        self.assertEqual(lead_resp.json()['ancestors'], ancestor_data)

    def test_lead_search_endpoint(self):
        lead_emails = Lead.objects.filter(pk__range=(4, 7))
        lead_ids = Lead.objects.filter(pk__range=(1, 4))
        all_leads = list(lead_emails.union(lead_ids).values_list('id', flat=True).order_by('id'))

        lead_emails_invalid = list(lead_emails.values_list('data__lead_data__email', flat=True))
        lead_emails_invalid.extend(['yoyo@yahoo.com', 'suhhdude@aol.net'])

        lead_ids_invalid = list(lead_ids.values_list('id', flat=True))
        invalid_ids = [6969420, 42069]
        lead_ids_invalid.extend(invalid_ids)

        lead_search_data = {
            'emails': ', '.join(lead_emails_invalid),
            'ids': ', '.join(map(str, lead_ids_invalid))
        }
        lead_search_resp = self.c.get(self.lead_search_url, lead_search_data)

        resp_leads = [lead['id'] for lead in lead_search_resp.json()['leads']]
        self.assertEqual(resp_leads, all_leads)

        invalid_in_resp = [int(id.strip("\'")) for id in lead_search_resp.json()[
            'invalid_ids'].strip("][").split(', ')]
        self.assertEqual(invalid_in_resp, invalid_ids)

    def test_lead_search_csv_endpoint(self):
        lead_ids = Lead.objects.all()[:3]
        lead_search_data = {
            'ids': ','.join([str(lead.pk) for lead in lead_ids]),
            'csv_download': True
        }
        lead_search_csv_response = self.c.get(self.lead_search_url, lead_search_data)
        self.assertEqual(lead_search_csv_response.headers['Content-Type'], 'text/csv')

        # Converts csv to list of dictionaries
        csv_content = csv_parse_to_dict(csv_field=lead_search_csv_response.content)
        for data in csv_content:
            expected_lead_data = Lead.objects.get(pk=data.get('id'))
            self.assertEqual(data.get('email'), expected_lead_data.lead_data.get('email'))
            self.assertEqual(int(data.get('phone')), expected_lead_data.lead_data.get('phone'))
            self.assertEqual(int(data.get('postal_code')), expected_lead_data.lead_data.get('postal_code'))
            self.assertEqual(data.get('city'), expected_lead_data.lead_data.get('city'))
            self.assertEqual(data.get('campaign_code'),
                             expected_lead_data.campaign.code if expected_lead_data.campaign else '')
            self.assertEqual(data.get('offer_contract'),
                             expected_lead_data.offer.name if expected_lead_data.offer else '')

    def test_analytics_user_client_permissions(self):
        """
        Test that a non admin user only sees data from their related client
        """
        user_data = {'first_name': 'testing',
                     'last_name': 'account',
                     'email': 'testing@gmail.com',
                     'client': self.partner_client}
        non_admin_user = User.objects.create(**user_data)

        self.c.force_login(non_admin_user)
        partner_response = self.analytics_endpoint(self.partner_client_url, {'start_date': self.date_start})
        partner_expected = {'lead_count': 245,
                            'sold_count': 245,
                            'revenue': 1085,
                            'margin': 810,
                            'payout': 75,
                            'scrub_rate': '0.00',
                            'margin_percent': '0.75'}
        self.assertEqual(partner_response.json()['totals'], partner_expected)

        buyer_response = self.analytics_endpoint(self.buyer_client_url, {'start_date': self.date_start})
        buyer_expected = {'lead_count': None,
                          'sold_count': None,
                          'revenue': None,
                          'margin': None,
                          'payout': None,
                          'scrub_rate': None,
                          'margin_percent': None}
        self.assertEqual(buyer_response.json()['totals'], buyer_expected)

    def analytics_endpoint(self, endpoint, endpoint_data):
        return self.c.get(endpoint, endpoint_data)

    def lead_counts(self, traversal, comparison):
        q_filter = Q(**{traversal: comparison})
        leads = Lead.objects.filter(q_filter)

        lead_count = leads.count() if leads.count() else None
        sold_count = leads.filter(sold_at__isnull=False).count() if leads.filter(
            sold_at__isnull=False).count() else None

        return lead_count, sold_count

    def create_partner(self):
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.partner_client = Client.objects.create(name='Education Dynamics', slug='education_dynamics')
        self.partner_contract = PartnerContract.objects.create(client=self.partner_client,
                                                               name='Education Dynamics',
                                                               status='active',
                                                               vertical=self.vertical)
        self.partner_contract_child1 = PartnerContract.objects.create(client=self.partner_client,
                                                                      name='Education Dynamics Web',
                                                                      status='active',
                                                                      parent=self.partner_contract,
                                                                      vertical=self.vertical)
        self.partner_contract_child2 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Call',
            status='active',
            parent=self.partner_contract,
            vertical=self.vertical)
        self.partner_contract_descendant1 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Web Capped',
            status='active',
            parent=self.partner_contract_child1,
            vertical=self.vertical)
        self.partner_contract_descendant2 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Web Uncapped',
            status='active',
            parent=self.partner_contract_child1,
            vertical=self.vertical)
        self.partner_contract_deep_descendant1 = PartnerContract.objects.create(
            client=self.partner_client,
            name='Education Dynamics Web Capped Nested',
            status='active',
            parent=self.partner_contract_descendant1,
            vertical=self.vertical)
        self.campaign_contract = Campaign.objects.create(
            contract=self.partner_contract,
            code='EDY-1ATQT7ZUF7',
            name='Web - Primary')
        self.campaign_child1 = Campaign.objects.create(
            contract=self.partner_contract_child1,
            code='EDY-2ERADPO82E',
            name='Web - Secondary')
        self.campaign_child2 = Campaign.objects.create(
            contract=self.partner_contract_child2,
            code='EDY-1ATQT7ZUF7',
            name='Call')
        self.campaign_descendant1 = Campaign.objects.create(
            contract=self.partner_contract_descendant1,
            code='EDY-2ERADPO82E',
            name='Web - Capped')
        self.campaign_descendant2 = Campaign.objects.create(
            contract=self.partner_contract_descendant2,
            code='EDY-2ERADPO82E',
            name='Web - Uncapped')
        self.campaign_deep_descendant1 = Campaign.objects.create(
            contract=self.partner_contract_deep_descendant1,
            code='EDY-2ERADPO82E',
            name='Web - Capped Nested 1')
        self.campaign_deep_descendant1b = Campaign.objects.create(
            contract=self.partner_contract_deep_descendant1,
            code='EDY-2ERADPO82E',
            name='Web - Capped Nested 2')

    def create_buyer(self):
        self.buyer_client = Client.objects.create(name='IEC', slug='iec')
        self.buyer_contract = BuyerContract.objects.create(
            client=self.buyer_client,
            name='UEI',
            rpl=10,
            status='active',
            vertical=self.vertical)
        self.buyer_contract_child1 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Capped',
            rpl=10,
            status='active',
            parent=self.buyer_contract,
            vertical=self.vertical)
        self.buyer_contract_child2 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Uncapped',
            rpl=10,
            status='active',
            parent=self.buyer_contract,
            vertical=self.vertical)
        self.buyer_contract_descendant1 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Bakersfield',
            rpl=10,
            status='active',
            parent=self.buyer_contract_child2,
            vertical=self.vertical)
        self.buyer_contract_descendant2 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Washington',
            rpl=10,
            status='active',
            parent=self.buyer_contract_child2,
            vertical=self.vertical)
        self.buyer_contract_deep_descendant1 = BuyerContract.objects.create(
            client=self.buyer_client,
            name='Bakersfield Military',
            rpl=10,
            status='active',
            parent=self.buyer_contract_child2,
            vertical=self.vertical)
        self.brand_main = Brand.objects.create(name='UEI College')
        self.campus_main = Campus.objects.create(name='Bakersfield',
                                                 phone_number='4804206969',
                                                 brand=self.brand_main)
        self.brand_secondary = Brand.objects.create(name='Florida Career College')
        self.campus_secondary = Campus.objects.create(name='Boynton Beach',
                                                      phone_number='4804206969', brand=self.brand_secondary)
        self.product_main = Product.objects.create(name='Medical Assistant', product_group=self.campus_main)
        self.product_secondary = Product.objects.create(name='Automotive Technician',
                                                        product_group=self.campus_main)
        self.offer_contract_main = OfferContract.objects.create(
            client=self.buyer_client, name='Medical Assistant', status='active',
            offer_data={'product_id': self.product_main.pk}, parent=self.buyer_contract)
        self.offer_contract_child1a = OfferContract.objects.create(
            client=self.buyer_client, name='Automotive Technician', status='active',
            offer_data={'product_id': self.product_secondary.pk}, parent=self.buyer_contract_child1)
        self.offer_contract_child1b = OfferContract.objects.create(
            client=self.buyer_client, name='Automotive Repair', status='active',
            offer_data={'product_id': self.product_secondary.pk}, parent=self.buyer_contract_child1)
        self.offer_contract_descendant1a = OfferContract.objects.create(
            client=self.buyer_client, name='Motorcycle Repair', status='active',
            offer_data={'product_id': self.product_secondary.pk}, parent=self.buyer_contract_descendant1)
        self.offer_contract_descendant1b = OfferContract.objects.create(
            client=self.buyer_client, name='Motorcycle Engineer', status='active',
            offer_data={'product_id': self.product_secondary.pk}, parent=self.buyer_contract_descendant1)
        self.offer_contract_descendant2 = OfferContract.objects.create(
            client=self.buyer_client, name='Masters in Medical Assistanting', status='active',
            offer_data={'product_id': self.product_main.pk}, parent=self.buyer_contract_descendant2)
        self.offer_contract_deep_descendant1 = OfferContract.objects.create(
            client=self.buyer_client, name='Doctorate in Medical Assistanting', status='active',
            offer_data={'product_id': self.product_main.pk}, parent=self.buyer_contract_deep_descendant1)

    def create_integration(self):
        self.integration_client = Client.objects.create(name='ApiContract', slug='api')
        self.integration_contract = ApiIntegrationContract.objects.create(
            client=self.integration_client,
            order=1,
            name='Integration Contract Main',
            vertical=self.vertical
        )
        Lead.objects.create(
            api_contract=self.integration_contract,
            data={
                'email': 'notha_test@msn.net',
                'first_name': 'Joh',
                'last_name': 'Smith',
                'postal_code': 81402,
                'address': '1234 S Siena Dr.',
                'city': 'Ely',
                'state': 'UT',
                'phone': randint(1111111111, 9999999999),
                'year_birth': randint(1978, 2006),
                'hs_grad_year': randint(1995, 2021)
            }
        )

    def create_leads(self):
        first_names = ['Alexa', 'Kayden', 'Janiyah', 'Alden', 'Amara', 'Julianna', 'Teresa', 'Mark', 'Cason',
                       'Phoenix', 'August', 'Jocelynn', ]
        last_names = ['Conway', 'Brock', 'Olson', 'Esparza', 'Carson', 'Choi', 'Baird', 'Mason', 'Morris',
                      'Benitez', 'Cantu', 'Gonzales', ]
        states = ['AL', 'AK', 'AS', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'DC', 'FM', 'FL', 'GA', 'GU', 'HI',
                  'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MH', 'MD', 'MA', 'MI', 'MN', 'MS', 'MO',
                  'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY', 'NC', 'ND', 'MP', 'OH', 'OK', 'OR', 'PW', 'PA',
                  'PR', 'RI', 'SC', 'SD', 'TN', 'TX', 'UT', 'VT', 'VI', 'VA', 'WA', 'WV', 'WI', 'WY', ]
        street_names = ['Cypress Court', '6th Avenue', 'Fawn Court', '5th Avenue', 'Fairview Road',
                        'Williams Street', 'Briarwood Court', 'Main Street West', 'Summit Avenue',
                        'Jackson Street', 'Fieldstone Drive', 'Morris Street', ]
        cities = ['Ely', 'Altus', 'Seward', 'Pocatello', 'Muskogee', 'El Centro', 'Dothan', 'College Park',
                  'Saugus', 'Charles Town', ]
        bulk_lead_list = []
        for campaign in [self.campaign_contract,
                         self.campaign_child1,
                         self.campaign_child2,
                         self.campaign_descendant1,
                         self.campaign_descendant2,
                         self.campaign_deep_descendant1,
                         self.campaign_deep_descendant1b
                         ]:
            for offer_contract in [self.offer_contract_main,
                                   self.offer_contract_child1a,
                                   self.offer_contract_child1b,
                                   self.offer_contract_descendant1a,
                                   self.offer_contract_descendant1b,
                                   self.offer_contract_descendant2,
                                   self.offer_contract_deep_descendant1]:
                for day in self.date_range(self.start_date, self.end_date):
                    email = ''.join(choices(string.ascii_letters + string.digits, k=10)) + '@gmail.com'
                    revenue = randint(20, 50)
                    payout = randint(10, 15)
                    margin = revenue - payout
                    address = str(randint(100, 9999)) + ' ' + choice(street_names)
                    bulk_lead_list.append(Lead(
                        created_at=day,
                        revenue=revenue,
                        payout=payout,
                        margin=margin,
                        data={
                            'lead_data': {
                                'email': email,
                                'first_name': choice(first_names),
                                'last_name': choice(last_names),
                                'address': address,
                                'city': choice(cities),
                                'state': choice(states),
                                'postal_code': randint(11111, 99999),
                                'phone': randint(1111111111, 9999999999),
                                'year_birth': randint(1978, 2006),
                                'hs_grad_year': randint(1995, 2021)
                            }
                        },
                        campaign=campaign,
                        offer=offer_contract.offer,
                        sold_at=day))
        Lead.objects.bulk_create(bulk_lead_list)



    @staticmethod
    def date_range(start, end):
        for n in range(int((end - start).days)):
            yield start + datetime.timedelta(n)
