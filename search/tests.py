import json

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer
from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from forms.models import BaseOptionField, BaseOption, \
    OptionField, Option
from locations import constants as loc_constants
from locations.models import Location
from partners.models import Campaign, PartnerContract
from products.models.core_models import *
from products.models.education_models import *


class SearchAPITest(TenantTestCase):
    def setUp(self):
        self.world = Location.objects.create(name='Earth', code='earth',
                                             scope=loc_constants.SCOPE_PLANET)
        self.location = Location.objects.create(
            name='84105', code='84105', scope=loc_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        self.client = ClientModel.objects.create(
            name='Powerlifting Gyms', slug='powerlifting-gym')

        self.buyer_contract_parent = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms')
        self.buyer_contract_parent.geo.locations.add(self.location)
        self.buyer_contract_parent.geo.save()

        self.base_hs_grad_year_field = BaseOptionField.objects.create(
            label='High School Grad Year', name='hs_grad_year',
            description='High School Grad Year', type='select')
        self.base_hs_grad_year_option_1 = BaseOption.objects.create(
            label='1995', value='1995', order='0', field=self.base_hs_grad_year_field)
        self.base_hs_grad_year_option_2 = BaseOption.objects.create(
            label='1996', value='1996', order='1', field=self.base_hs_grad_year_field)

        self.hs_grad_year_field = OptionField.objects.create(
            base_field=self.base_hs_grad_year_field,
            label='High School Grad year',
            mapping='hsgradyear',
            deliver=True,
            form=self.buyer_contract_parent.form)

        self.hs_grad_year_field_option_1 = Option.objects.create(
            order=0, label='1995', mapping='1995', scrub=True,
            field=self.hs_grad_year_field, base_option=self.base_hs_grad_year_option_1)

        self.hs_grad_year_field_option_2 = Option.objects.create(
            order=1, label='1996', mapping='1996', scrub=False,
            field=self.hs_grad_year_field, base_option=self.base_hs_grad_year_option_2)

        self.partner_contract_parent = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah')
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract_parent,
            partner_contract=self.partner_contract_parent)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract_parent, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(name='Test Brand', alias='TB',
                                          short_description='testing',
                                          website='www.testbrand.com')
        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, vertical='solar')
        self.product = Product.objects.create(name='Test Product',
                                              short_description='testing',
                                              product_group=self.product_group)
        self.offer = Offer.objects.create(name='test offer',
                                          contract=self.buyer_contract_parent,
                                          product=self.product)

    def test_search_api_suppressions(self):
        """Test SearchAPI For BuyerContractSuppressionMixin.is_suppressed"""
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='zack', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        non_suppressed_response = self.c.get('/api/search/',
                                             {'campaign': self.campaign.code,
                                              'postal_code': self.location.code,
                                              'hs_grad_year': '1996'})
        self.maxDiff = None
        # Assert that non suppressed offers return correct response
        self.assertEqual(json.loads(
            non_suppressed_response.content.decode('utf-8')), {
            'offers': [{
                'name': 'test offer', 'id': 1, 'contract': 1,
                'form': [{'id': 1, 'options':
                    [{'id': 1, 'order': 0, 'label': '1995',
                      'mapping': '1995', 'scrub': True,
                      'hide': False, 'field': 1, 'base_option': 1},
                     {'id': 2, 'order': 1, 'label': '1996',
                      'mapping': '1996', 'scrub': False,
                      'hide': False, 'field': 1, 'base_option': 2}
                     ],
                          'label': 'High School Grad year',
                          'mapping': 'hsgradyear',
                          'deliver': True,
                          'form': 1,
                          'base_field': 1}],
                'product': 1
            }]
        })

        # Suppress Contract Relation to test the difference in response
        relationship = ContractRelation.objects.get(pk=1)
        relationship.suppressed = True
        relationship.save()
        suppressed_response = self.c.get('/api/search/',
                                         {'campaign': self.campaign.code,
                                          'postal_code': self.location.code})

        # Assert that suppressed response doesn't return anything
        self.assertEqual(
            json.loads(suppressed_response.content.decode('utf-8')),
            {'offers': []})
