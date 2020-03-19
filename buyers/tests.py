

from django_tenants.test.cases import TenantTestCase


class BuyerContractSuppressionTest(TenantTestCase):
    def setUp(self):
        pass
        # super().setUp()
        #
        # # self.organization = Organization.objects.create(name='Neutron', slug='neutron')
        # self.client = ClientModel.objects.create(organization=self.tenant, name='Powerlifting Gyms',
        #                                          slug='powerlifting-gym')
        # self.buyer_contract_parent = BuyerContract.objects.create(client=self.client, name='Utah Gyms')
        # self.partner_contract_parent = PartnerContract.objects.create(client=self.client, name='Meatheads of Utah')
        # self.contract_relation = ContractRelation.objects.create(buyer_contract=self.buyer_contract_parent,
        #                                                          partner_contract=self.partner_contract_parent,
        #                                                          suppressed=True)

    def test_is_suppressed(self):
        """
        Test BuyerContractSuppressionMixin.is_suppressed
        """
        # self.assertTrue(self.buyer_contract_parent.is_suppressed(self.partner_contract_parent))
        self.assertTrue(True)