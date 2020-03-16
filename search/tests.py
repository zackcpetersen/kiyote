from django.test import Client, TestCase
from django.contrib.auth.models import User

from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from buyers.models import BuyerContract, Offer
from organizations.models import Organization
from partners.models import Campaign, PartnerContract
from products.models import Product

import json


class SearchAPITest(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name='Neutron', slug='neutron')
        self.client = ClientModel.objects.create(organization=self.organization, name='Powerlifting Gyms',
                                            slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(buyer_contract=self.buyer_contract_parent,
                                                                 partner_contract=self.partner_contract_parent)
        self.campaign = Campaign.objects.create(contract=self.partner_contract_parent, name='powerlift',
                                                code='123_powerlift')
        self.product = Product.objects.create(name='test product')
        self.offer = Offer.objects.create(name='test offer', contract=self.buyer_contract_parent, product=self.product)

    def test_search_api_suppressions(self):
        """Test SearchAPI For BuyerContractSuppressionMixin.is_suppressed"""
        User.objects.create_user('zack', email=None, password='test')
        self.c = Client()
        # Does this need to even have token Auth? search may not need it
        self.login_response = self.c.post('/api/accounts/login/', data={'username': 'zack', 'password': 'test'})
        self.key = self.login_response.json()['key']

        non_suppressed_response = self.c.get('/api/search/', {'campaign': self.campaign.code}, headers={
            'Authorization': 'Token {}'.format(self.key)
        })

        # Assert that non suppressed offers return correct response
        self.assertEqual(json.loads(non_suppressed_response.content.decode('utf-8')), {
            'offers': [{
                'name': 'test offer', 'pk': 1, 'contract': 1, 'form': [], 'product': 1
            }]
        })

        # Suppress Contract Relation to test the difference in response
        relationship = ContractRelation.objects.get(pk=1)
        relationship.suppressed = True
        relationship.save()
        suppressed_response = self.c.get('/api/search/', {'campaign': self.campaign.code}, headers={
            'Authorization': 'Token {}'.format(self.key)
        })

        # Assert that suppressed response doesn't return anything
        self.assertEqual(json.loads(suppressed_response.content.decode('utf-8')), {
            'offers': []})
