from django.test import Client, TestCase

from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from buyers.models import BuyerContract
from organizations.models import Organization
from partners.models import Campaign, PartnerContract


class SearchAPITest(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(name='Neutron', slug='neutron')
        self.client = ClientModel.objects.create(organization=self.organization, name='Powerlifting Gyms',
                                            slug='powerlifting-gym')
        self.buyer_contract_parent = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        self.partner_contract_parent = PartnerContract.objects.create(client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(buyer_contract=self.buyer_contract_parent,
                                                                 partner_contract=self.partner_contract_parent,
                                                                 suppressed=True)
        self.campaign = Campaign.objects.create(contract=self.partner_contract_parent, name='powerlift',
                                                code='123_powerlift')
    def test_search_api(self):
        """Test SearchAPI For BuyerContractSuppressionMixin.is_suppressed"""
        c = Client()
        response = c.get('/api/search/', {'campaign': self.campaign.code})

        self.assertEqual(response.status_code, '200')
