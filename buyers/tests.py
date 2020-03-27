from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from buyers.models import BuyerContract
from partners.models import PartnerContract


class BuyerContractSuppressionTest(TenantTestCase):
    def setUp(self):
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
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
        self.assertTrue(self.buyer_contract_parent.is_suppressed(
            self.partner_contract_parent))


class BuyerContractCapsTest(TenantTestCase):
    def test_is_capped(self):
        """
        Test BuyerContractCapsMixin.is_capped
        """
        pass

    def test_month_cap_is_capped(self):
        """
        Test BuyerContractCapsMixin.month_cap_is_capped
        """
        pass

    def test_day_cap_is_capped(self):
        """
        Test BuyerContractCapsMixin.day_cap_is_capped
        """
        pass

    def test_lead_count_by_day_queryset(self):
        """
        Test BuyerContractCapsMixin.lead_count_by_day
        """
        pass

    def test_lead_count_by_month_queryset(self):
        """
        Test BuyerContractCapsMixin.lead_count_by_month
        """
        pass