from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer, OfferContract
from clients.models import Client as ClientModel
from contracts.models import ContractRelation
from forms.models import BaseOptionField, BaseOption, \
    OptionField, Option
from locations import constants as loc_constants
from locations.models import Location
from partners.models import Campaign, Channel, PartnerContract
from products.models.core_models import *
from products.models.education_models import *


class SearchAPITest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.world = Location.objects.create(name='Earth', code='earth',
                                             scope=loc_constants.SCOPE_PLANET)
        self.location = Location.objects.create(
            name='84105', code='84105', scope=loc_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        self.client = ClientModel.objects.create(
            name='Powerlifting Gyms', slug='powerlifting-gym')
        
        self.channel = Channel.objects.create(name='my channel')

        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms')
        self.buyer_contract.geo.locations.add(self.location)
        self.buyer_contract.geo.save()
        self.buyer_contract.channels.add(self.channel)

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
            form=self.buyer_contract.form)

        self.hs_grad_year_field_option_1 = Option.objects.create(
            order=0, label='1995', mapping='1995', scrub=True,
            field=self.hs_grad_year_field, base_option=self.base_hs_grad_year_option_1)

        self.hs_grad_year_field_option_2 = Option.objects.create(
            order=1, label='1996', mapping='1996', scrub=False,
            field=self.hs_grad_year_field, base_option=self.base_hs_grad_year_option_2)

        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah', channel=self.channel)
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(name='Test Brand', alias='TB',
                                          short_description='testing',
                                          website='www.testbrand.com')
        self.vertical = 'education'
        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, vertical=self.vertical)
        self.product = Product.objects.create(name='Test Product',
                                              short_description='testing',
                                              product_group=self.product_group)
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='test offer',
            parent=self.buyer_contract)
        self.offer = Offer.objects.create(name=self.offer_contract.name,
                                          contract=self.offer_contract,
                                          product=self.product)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')
        self.vertical = 'education'
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_search_api_suppressions(self):
        """Test SearchAPI For ContractSuppressionMixin.is_suppressed"""
        data = {'campaign': self.campaign.code,
                'postal_code': self.location.code,
                'vertical': self.vertical}
        non_suppressed_response = self.c.get('/api/search/', data)

        # Assert that non suppressed offers return correct response
        self.assertEqual(non_suppressed_response.json()['num_brands'], 1)

        # Suppress Contract Relation to test the difference in response
        contract_relation_api = '{}{}/'.format('/api/contract-relations/',
                                               self.contract_relation.pk)
        contract_relation_get_response = self.c.get(contract_relation_api)
        patch_data = contract_relation_get_response.json()
        patch_data.update({'id': self.contract_relation.pk, 'suppressed': True})

        # Patch response
        self.c.patch(
            contract_relation_api, content_type='application/json', data=patch_data)

        # Search again
        suppressed_response = self.c.get('/api/search/', data)

        # Assert that suppressed response doesn't return anything
        self.assertEqual(suppressed_response.json()['num_brands'], 0)


class SearchFilteringTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.world = Location.objects.create(name='Earth', code='earth',
                                             scope=loc_constants.SCOPE_PLANET)
        self.location = Location.objects.create(
            name='84105', code='84105', scope=loc_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        self.client = ClientModel.objects.create(
            name='Powerlifting Gyms', slug='powerlifting-gym')

        self.channel = Channel.objects.create(name='my channel')

        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms')
        self.buyer_contract.geo.locations.add(self.location)
        self.buyer_contract.geo.save()
        self.buyer_contract.channels.add(self.channel)

        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah', channel=self.channel)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(name='Test Brand', alias='TB',
                                          short_description='testing',
                                          website='www.testbrand.com')
        self.vertical = 'education'
        self.product_group = Campus.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, vertical=self.vertical, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)
        self.area_of_interest = AreaOfInterest.objects.create(
            title='Business & Management')
        self.area_of_interest2 = AreaOfInterest.objects.create(
            title='Computers')
        self.degree_level = EducationDegreeLevel.objects.create(
            name='Associates')
        self.degree_level2 = EducationDegreeLevel.objects.create(
            name='Bachelors')

        self.product = EducationProduct.objects.create(
            name='Test Product', short_description='testing',
            product_group=self.product_group, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest, description='testing')
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='test offer',
            parent=self.buyer_contract)
        self.offer = Offer.objects.create(name=self.offer_contract.name,
                                          contract=self.offer_contract,
                                          product=self.product)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_area_of_interest(self):
        # Test Area of Interest filtering functionality
        data = {'campaign': self.campaign.code,
                'postal_code': self.location.code,
                'vertical': self.vertical,
                'area_of_interest': self.area_of_interest.pk}

        aoi_filtered_response = self.c.get('/api/search/', data)

        # Assert that AOI match returns correct offers
        self.assertEqual(
            aoi_filtered_response.json(),
            {'brands': [{
                'brand_id': 1,
                'brand_name': 'Test Brand',
                'buyer_contracts': [{
                    'contract_id': 1,
                    'contract_name': 'Utah Gyms',
                    'client': 1,
                    'parent': None,
                    'buyer_group': None,
                    'revenue_method': None,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': 1,
                        'contract_name': 'test offer',
                        'parent': 1,
                        'offers': [{
                            'offer_id': 1,
                            'offer_name': 'test offer',
                            'product_group': {
                                'id': 1,
                                'name': 'Test Product Group',
                                'short_description': 'testing',
                                'vertical': 'education',
                                'is_online': False,
                                'address1': '123 test ln',
                                'address2': 'Ste 300',
                                'city': 'Salt Lake City',
                                'state': 'UT',
                                'postal_code': '84101',
                                'phone_type': 'work',
                                'phone_number': '8015551234',
                                'phone_extension': '1234',
                                'description': 'testing',
                                'brand': 1
                            },
                            'product': {
                                'id': 1,
                                'name': 'Test Product',
                                'short_description': 'testing',
                                'description': 'testing',
                                'product_group': 1,
                                'area_of_interest': 1,
                                'degree_level': 1
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 1, 'num_offers': 1}
        )

        data = {'campaign': self.campaign.code,
                'postal_code': self.location.code,
                'vertical': self.vertical,
                'area_of_interest': self.area_of_interest2.pk}

        aoi_not_match_response = self.c.get('/api/search/', data)

        # Assert that non-matching AOI returns nothing
        self.assertEqual(
            aoi_not_match_response.json(),
            {'brands': [],
             'num_brands': 0,
             'num_offers': 0}
        )

    def test_degree_level(self):
        # Test Degree Level filtering functionality
        data = {'campaign': self.campaign.code,
                'postal_code': self.location.code,
                'vertical': self.vertical,
                'degree_level': self.degree_level.pk}

        degree_level_filtered_response = self.c.get('/api/search/', data)

        # Assert that Degree Level match returns correct offers
        self.assertEqual(
            degree_level_filtered_response.json(),
            {'brands': [{
                'brand_id': 2,
                'brand_name': 'Test Brand',
                'buyer_contracts': [{
                    'contract_id': 2,
                    'contract_name': 'Utah Gyms',
                    'client': 2,
                    'parent': None,
                    'buyer_group': None,
                    'revenue_method': None,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': 2,
                        'contract_name': 'test offer',
                        'parent': 2,
                        'offers': [{
                            'offer_id': 2,
                            'offer_name': 'test offer',
                            'product_group': {
                                'id': 2,
                                'name': 'Test Product Group',
                                'short_description': 'testing',
                                'vertical': 'education',
                                'is_online': False,
                                'address1': '123 test ln',
                                'address2': 'Ste 300',
                                'city': 'Salt Lake City',
                                'state': 'UT',
                                'postal_code': '84101',
                                'phone_type': 'work',
                                'phone_number': '8015551234',
                                'phone_extension': '1234',
                                'description': 'testing',
                                'brand': 2
                            },
                            'product': {
                                'id': 2,
                                'name': 'Test Product',
                                'short_description': 'testing',
                                'description': 'testing',
                                'product_group': 2,
                                'area_of_interest': 3,
                                'degree_level': 3
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 1, 'num_offers': 1}
        )

        data = {'campaign': self.campaign.code,
                'postal_code': self.location.code,
                'vertical': self.vertical,
                'degree_level': self.degree_level2.pk}

        degree_level_not_match_response = self.c.get('/api/search/', data)

        # Assert that non-matching Degree Level returns nothing
        self.assertEqual(
            degree_level_not_match_response.json(),
            {'brands': [],
             'num_brands': 0,
             'num_offers': 0}
        )


class SearchFullTest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.world = Location.objects.create(name='Earth', code='earth',
                                             scope=loc_constants.SCOPE_PLANET)
        self.location = Location.objects.create(
            name='84105', code='84105', scope=loc_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        self.client = ClientModel.objects.create(
            name='Gragg Advertising', slug='gragg-advertising')

        self.channel = Channel.objects.create(name='my channel')

        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Keiser University')
        self.buyer_contract.geo.locations.add(self.location)
        self.buyer_contract.geo.save()
        self.buyer_contract.channels.add(self.channel)

        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah', channel=self.channel)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(name='Keiser University', alias='ku',
                                          short_description='testing',
                                          website='www.testbrand.com')
        self.vertical = 'education'
        self.product_group = Campus.objects.create(
            name='Fort Myers', short_description='testing',
            brand=self.brand, vertical=self.vertical, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)
        self.area_of_interest = AreaOfInterest.objects.create(
            title='Business & Management')
        self.area_of_interest2 = AreaOfInterest.objects.create(
            title='Computers')
        self.degree_level = EducationDegreeLevel.objects.create(
            name='Associates')
        self.degree_level2 = EducationDegreeLevel.objects.create(
            name='Bachelors')

        self.product = EducationProduct.objects.create(
            name='Associate of Arts in Accounting', short_description='testing',
            product_group=self.product_group, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest, description='testing')
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Associate of Arts in Accounting',
            parent=self.buyer_contract)
        self.offer = Offer.objects.create(name=self.offer_contract.name,
                                          contract=self.offer_contract,
                                          product=self.product)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_full_implementation(self):
        data = {'campaign': self.campaign.code,
                'postal_code': self.location.code,
                'vertical': self.vertical,
                'degree_level': self.degree_level.pk,
                'area_of_interest': self.area_of_interest.pk}

        full_implementation_response = self.c.get('/api/search/', data)

        self.assertEqual(
            full_implementation_response.json(),
            {'brands': [{
                'brand_id': 1,
                'brand_name': 'Keiser University',
                'buyer_contracts': [{
                    'contract_id': 1,
                    'contract_name': 'Keiser University',
                    'client': 1,
                    'parent': None,
                    'buyer_group': None,
                    'revenue_method': None,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': 1,
                        'contract_name': 'Associate of Arts in Accounting',
                        'parent': 1,
                        'offers': [{
                            'offer_id': 1,
                            'offer_name': 'Associate of Arts in Accounting',
                            'product_group': {
                                'id': 1,
                                'name': 'Fort Myers',
                                'short_description': 'testing',
                                'vertical': 'education',
                                'is_online': False,
                                'address1': '123 test ln',
                                'address2': 'Ste 300',
                                'city': 'Salt Lake City',
                                'state': 'UT',
                                'postal_code': '84101',
                                'phone_type': 'work',
                                'phone_number': '8015551234',
                                'phone_extension': '1234',
                                'description': 'testing',
                                'brand': 1
                            },
                            'product': {
                                'id': 1,
                                'name': 'Associate of Arts in Accounting',
                                'short_description': 'testing',
                                'description': 'testing',
                                'product_group': 1,
                                'area_of_interest': 1,
                                'degree_level': 1
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 1, 'num_offers': 1}
        )
