from django.test import Client, TestCase
from django.contrib.auth.models import User

from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from buyers.models import BuyerContract
from organizations.models import Organization
from partners.models import PartnerContract

import json


class BuyerContractSuppressionTest(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name='Neutron', slug='neutron')
        self.client = ClientModel.objects.create(organization=self.organization, name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(buyer_contract=self.buyer_contract_parent,
                                                                 partner_contract=self.partner_contract_parent,
                                                                 suppressed=True)

    def test_is_suppressed(self):
        """
        Test BuyerContractSuppressionMixin.is_suppressed
        """
        self.assertTrue(self.buyer_contract_parent.is_suppressed(self.partner_contract_parent))
