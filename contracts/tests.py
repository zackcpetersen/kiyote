from django.test import Client, TransactionTestCase
from accounts.models import User

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from buyers.models import BuyerContract
from organizations.models import Organization
from partners.models import PartnerContract

import json


class ContractRelationSuppressionUpdateTest(TenantTestCase):

    def setUp(self):
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(buyer_contract=self.buyer_contract_parent,
                                                                 partner_contract=self.partner_contract_parent,
                                                                 suppressed=False)
        self.user = User.objects.create_user(email='test@gmail.com', first_name='zack', last_name='test', password='test')

    def test_update_contract_relation_suppression(self):
        """
        Test PartnerSuppressionViewSet to update suppressions
        """
        self.c = TenantClient(self.tenant)
        self.login_response = self.c.post('/api/accounts/login/', data={
            'username': 'test@gmail.com', 'password': 'test'
        })
        self.key = self.login_response.json()['key']

        add_suppression = self.contract_relation_response(True)
        self.assertEqual(add_suppression, {
            'id': 1, 'buyer_contract': 1, 'partner_contract': 1, 'suppressed': True
        })

        remove_suppression = self.contract_relation_response(False)
        self.assertEqual(remove_suppression, {
            'id': 1, 'buyer_contract': 1, 'partner_contract': 1, 'suppressed': False
        })

    def contract_relation_response(self, suppressed):
        contract_relation = ContractRelation.objects.get(buyer_contract=self.buyer_contract_parent.pk,
                                                         partner_contract=self.partner_contract_parent.pk)

        suppression_response = self.c.patch('/api/partner-suppressions/{}/'.format(contract_relation.pk),
                                            content_type='application/json',
                                            headers={'Authorization': 'Token {}'.format(self.key)}, data={
                # Can use either 'id' OR buyer_contract.pk AND partner_contract.pk to change suppression
                'buyer_contract': self.buyer_contract_parent.pk,
                'partner_contract': self.partner_contract_parent.pk,
                'suppressed': suppressed
            })

        return json.loads(suppression_response.content.decode('utf-8'))
