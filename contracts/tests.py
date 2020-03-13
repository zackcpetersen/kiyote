from django.test import Client, TestCase
from django.contrib.auth.models import User

from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from buyers.models import BuyerContract
from organizations.models import Organization
from partners.models import PartnerContract

import json


class ContractRelationSuppressionUpdateTest(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name='Neutron', slug='neutron')
        self.client = ClientModel.objects.create(organization=self.organization, name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(buyer_contract=self.buyer_contract_parent,
                                                                 partner_contract=self.partner_contract_parent,
                                                                 suppressed=False)

    def test_update_contract_relation_suppression(self):
        """
        Test PartnerSuppressionViewSet to update suppressions
        """
        User.objects.create_user('zack', email=None, password='test')
        self.c = Client()


        # self.c.login(username='zack', password='test')
        self.login_response = self.c.post('/api/accounts/login/', data={'username': 'zack', 'password': 'test'})
        self.key = json.loads(self.login_response.content.decode('utf-8'))['key']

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
