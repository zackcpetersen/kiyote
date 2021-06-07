import copy

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer, OfferContract, BuyerGroup
from clients.models import Client as ClientModel
from contracts import constants as contract_constants
from contracts.models import ContractRelation, Vertical
from deliveries.models import BuyerDelivery
from forms import constants as form_constants
from forms.models import BaseOptionField, BaseOption, \
    OptionField, Option, BaseTextField, TextField, Form
from locations import constants as location_constants
from locations.models import Location
from partners.models import Campaign, Channel, PartnerContract, \
    PricingTierGroup, PricingTier
from products.models.core_models import *
from products.models.education_models import *


class SearchAPITest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.world = Location.objects.create(name='Earth', code='earth',
                                             scope=location_constants.SCOPE_PLANET)
        self.state = Location.objects.create(
            name='Utah', code='ut', world=self.world,
            scope=location_constants.SCOPE_REGION
        )
        self.city = Location.objects.create(
            name='Salt Lake City', code='salt lake city',
            parent=self.state, world=self.world,
            scope=location_constants.SCOPE_CITY
        )
        self.postal_code = Location.objects.create(
            name='84105', code='84105', parent=self.city,
            scope=location_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        self.client = ClientModel.objects.create(
            name='Powerlifting Gyms', slug='powerlifting-gym')
        
        self.channel = Channel.objects.create(name='my channel')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms', vertical=self.vertical)
        self.buyer_contract.geo.locations.add(self.postal_code)
        self.buyer_contract.geo.save()
        self.buyer_contract.channels.add(self.channel)

        self.base_hs_grad_year_field = BaseOptionField.objects.create(
            label='High School Grad Year', name='high_school_grad_year',
            description='High School Grad Year', type='select', required=False)
        self.base_hs_grad_year_option_1 = BaseOption.objects.create(
            label='1995', value='1995', order='0', field=self.base_hs_grad_year_field)
        self.base_hs_grad_year_option_2 = BaseOption.objects.create(
            label='1996', value='1996', order='1', field=self.base_hs_grad_year_field)

        self.hs_grad_year_field = OptionField.objects.create(
            base_field=self.base_hs_grad_year_field,
            label='High School Grad year',
            mapping='hsgradyear',
            deliver=True,
            form=self.buyer_contract.form,
            required=False)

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
        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand)
        self.product = Product.objects.create(name='Test Product',
                                              short_description='testing',
                                              product_group=self.product_group)
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='test offer',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_search_api_suppressions(self):
        """Test SearchAPI For ContractSuppressionMixin.is_suppressed"""
        data = {
            'email': self.user.email,
            'campaign': self.campaign.code,
            'vertical': contract_constants.VERTICAL_EDUCATION,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'phone': '3854206969',
            'address': '123 tall st',
            'postal_code': self.postal_code.code,
            'city': self.postal_code.parent.code,
            'state': self.postal_code.parent.parent.code,
            'education_level': 'some_college',
            'hs_grad_year': 1995,
            'birthdate': '09/08/1995',
            'gender': 'M',
            'learning_location_preference': 'both',
            'start_date': 'less_than_1_month',
            'how_likely_to_enroll': 'very_likely',
            'area_of_interest': search_constants.AREAS_OF_INTEREST[8][0],
            'degree_level': search_constants.DEGREE_LEVEL[0][0]
        }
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
                                             scope=location_constants.SCOPE_PLANET)
        self.state = Location.objects.create(
            name='Utah', code='ut', world=self.world,
            scope=location_constants.SCOPE_REGION
        )
        self.city = Location.objects.create(
            name='Salt Lake City', code='salt lake city',
            parent=self.state, world=self.world,
            scope=location_constants.SCOPE_CITY
        )
        self.postal_code = Location.objects.create(
            name='84105', code='84105', parent=self.city,
            scope=location_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        self.client = ClientModel.objects.create(
            name='Powerlifting Gyms', slug='powerlifting-gym')

        self.channel = Channel.objects.create(name='my channel')

        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms', priority=3, rpl=10.00, vertical=self.vertical)
        self.buyer_contract.geo.locations.add(self.postal_code)
        self.buyer_contract.channels.add(self.channel)

        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah', channel=self.channel)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(name='Test Brand', alias='TB',
                                          short_description='testing',
                                          website='www.testbrand.com')
        self.product_group = Campus.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)

        self.area_of_interest = search_constants.AREAS_OF_INTEREST[8][0]
        self.area_of_interest2 = search_constants.AREAS_OF_INTEREST[9][0]
        self.degree_level = search_constants.DEGREE_LEVEL[0][0]
        self.degree_level2 = search_constants.DEGREE_LEVEL[1][0]

        self.product = EducationProduct.objects.create(
            name='Test Product', short_description='testing',
            product_group=self.product_group, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest, description='testing')
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='test offer',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')
        self.search_data = {
            'email': self.user.email,
            'campaign': self.campaign.code,
            'vertical': contract_constants.VERTICAL_EDUCATION,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'phone': '3854206969',
            'address': '123 tall st',
            'postal_code': self.postal_code.code,
            'city': self.postal_code.parent.code,
            'state': self.postal_code.parent.parent.code,
            'education_level': 'some_college',
            'hs_grad_year': 2014,
            'birthdate': '09/08/1995',
            'gender': 'M',
            'learning_location_preference': 'both',
            'start_date': 'less_than_1_month',
            'how_likely_to_enroll': 'very_likely',
            'area_of_interest': self.area_of_interest,
            'degree_level': self.degree_level
        }

        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_area_of_interest(self):
        # Test Area of Interest filtering functionality
        area_of_interest_filtered_response = self.c.get('/api/search/', self.search_data)

        # Assert that AOI match returns correct offers
        self.assertEqual(
            area_of_interest_filtered_response.json(),
            {'brands': [{
                'brand_id': self.brand.pk,
                'brand_name': self.brand.name,
                'buyer_contracts': [{
                    'contract_id': self.buyer_contract.pk,
                    'contract_name': self.buyer_contract.name,
                    'client': self.buyer_contract.client.pk,
                    'parent': self.buyer_contract.parent,
                    'buyer_group': self.buyer_contract.buyer_group,
                    'revenue_method': self.buyer_contract.revenue_method,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': self.offer_contract.pk,
                        'contract_name': self.offer_contract.name,
                        'parent': self.offer_contract.parent.pk,
                        'offers': [{
                            'offer_id': self.offer.pk,
                            'offer_name': self.offer.name,
                            'product_group': {
                                'id': self.offer.product.product_group.pk,
                                'name': self.offer.product.product_group.name,
                                'short_description': self.offer.product.product_group.short_description,
                                'is_online': self.offer.product.product_group.campus.is_online,
                                'address1': self.offer.product.product_group.campus.address1,
                                'address2': self.offer.product.product_group.campus.address2,
                                'city': self.offer.product.product_group.campus.city,
                                'state': self.offer.product.product_group.campus.state,
                                'postal_code': self.offer.product.product_group.campus.postal_code,
                                'phone_type': self.offer.product.product_group.campus.phone_type,
                                'phone_number': self.offer.product.product_group.campus.phone_number,
                                'phone_extension': self.offer.product.product_group.campus.phone_extension,
                                'description': self.offer.product.product_group.campus.description,
                                'brand': self.offer.product.product_group.brand.pk
                            },
                            'product': {
                                'id': self.offer.product.pk,
                                'name': self.offer.product.name,
                                'short_description': self.offer.product.short_description,
                                'description': self.offer.product.educationproduct.description,
                                'product_group': self.offer.product.product_group.pk,
                                'area_of_interest': self.offer.product.educationproduct.area_of_interest,
                                'degree_level': self.offer.product.educationproduct.degree_level
                            }
                        }]
                    }]
                }]
            }],
                'num_brands': 1,
                'num_offers': 1,
                'errors': [],
                'external_results': []
            }
        )

        data = copy.deepcopy(self.search_data)
        data['area_of_interest'] = search_constants.AREAS_OF_INTEREST[9][0]

        area_of_interest_not_match_response = self.c.get('/api/search/', data)

        # Assert that non-matching AOI returns nothing
        self.assertEqual(
            area_of_interest_not_match_response.json(),
            {'brands': [],
             'num_brands': 0,
             'num_offers': 0,
             'errors': [],
             'external_results': []}
        )

    def test_degree_level(self):
        # Test Degree Level filtering functionality
        degree_level_filtered_response = self.c.get('/api/search/', self.search_data)

        # Assert that Degree Level match returns correct offers
        self.assertEqual(
            degree_level_filtered_response.json(),
            {'brands': [{
                'brand_id': self.brand.pk,
                'brand_name': self.brand.name,
                'buyer_contracts': [{
                    'contract_id': self.buyer_contract.pk,
                    'contract_name': self.buyer_contract.name,
                    'client': self.buyer_contract.client.pk,
                    'parent': self.buyer_contract.parent,
                    'buyer_group': self.buyer_contract.buyer_group,
                    'revenue_method': self.buyer_contract.revenue_method,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': self.offer_contract.pk,
                        'contract_name': self.offer_contract.name,
                        'parent': self.offer_contract.parent.pk,
                        'offers': [{
                            'offer_id': self.offer.pk,
                            'offer_name': self.offer.name,
                            'product_group': {
                                'id': self.offer.product.product_group.pk,
                                'name': self.offer.product.product_group.name,
                                'short_description': self.offer.product.product_group.short_description,
                                'is_online': self.offer.product.product_group.campus.is_online,
                                'address1': self.offer.product.product_group.campus.address1,
                                'address2': self.offer.product.product_group.campus.address2,
                                'city': self.offer.product.product_group.campus.city,
                                'state': self.offer.product.product_group.campus.state,
                                'postal_code': self.offer.product.product_group.campus.postal_code,
                                'phone_type': self.offer.product.product_group.campus.phone_type,
                                'phone_number': self.offer.product.product_group.campus.phone_number,
                                'phone_extension': self.offer.product.product_group.campus.phone_extension,
                                'description': self.offer.product.product_group.campus.description,
                                'brand': self.offer.product.product_group.brand.pk
                            },
                            'product': {
                                'id': self.offer.product.pk,
                                'name': self.offer.product.name,
                                'short_description': self.offer.product.short_description,
                                'description': self.offer.product.educationproduct.description,
                                'product_group': self.offer.product.product_group.pk,
                                'area_of_interest': self.offer.product.educationproduct.area_of_interest,
                                'degree_level': self.offer.product.educationproduct.degree_level
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 1,
                'num_offers': 1,
                'errors': [],
                'external_results': []
            })

        data = copy.deepcopy(self.search_data)
        data['degree_level'] = self.degree_level2

        degree_level_not_match_response = self.c.get('/api/search/', data)

        # Assert that non-matching Degree Level returns nothing
        self.assertEqual(
            degree_level_not_match_response.json(),
            {'brands': [],
             'num_brands': 0,
             'num_offers': 0,
             'errors': [],
             'external_results': []}
        )

    def test_sister_brands(self):
        data = copy.deepcopy(self.search_data)
        data['exclude_sister_brands_by_offer_id'] = self.offer.pk

        sister_brands_filtered_response = self.c.get('/api/search/', data)

        # Assert that exclude sister brands by offer id excludes correct brand
        self.assertEqual(
            sister_brands_filtered_response.json(),
            {'brands': [],
             'num_brands': 0,
             'num_offers': 0,
             'errors': [],
             'external_results': []})

    def test_minimum_rpl(self):
        partner_contract = PartnerContract.objects.create(
            client=self.client, name='Testing Corp', channel=self.channel,
            minimum_rpl=12.50)
        campaign = Campaign.objects.create(
            contract=partner_contract, name='testing-corp-web',
            code='123_testing_corp')

        data = copy.deepcopy(self.search_data)
        data['campaign'] = campaign.code

        minimum_rpl_filtered_response = self.c.get('/api/search/', data)

        # Assert that minimum_rpl check excludes correct buyer_contract
        self.assertEqual(
            minimum_rpl_filtered_response.json(),
            {'brands': [],
             'num_brands': 0,
             'num_offers': 0,
             'errors': [],
             'external_results': []}
        )

    def test_priority_ordering(self):
        client2 = ClientModel.objects.create(name='Cleaning Worldwide',
                                             slug='cleaning-worldwide')
        buyer_contract2 = BuyerContract.objects.create(
            client=client2, name='Shamwow Inc', priority=1, rpl=15.00, vertical=self.vertical)
        buyer_contract2.geo.locations.add(self.postal_code)
        buyer_contract2.channels.add(self.channel)
        brand2 = Brand.objects.create(name='Test Brand 2', alias='TB2',
                                      short_description='testing2',
                                      website='www.testbrand2.com')
        product_group2 = Campus.objects.create(
            name='Test Product Group2', short_description='testing2',
            brand=brand2, address1='456 test ln',
            address2='Ste 100', city='Salt Lake City', state='UT',
            postal_code='84103', phone_type='work', phone_number='8015555678',
            phone_extension='1234', description='testing2',
            is_online=False)
        product2 = EducationProduct.objects.create(
            name='Test Product2', short_description='testing2',
            product_group=product_group2, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest, description='testing2')
        offer_contract2 = OfferContract.objects.create(
            client=client2,
            name='test offer2',
            parent=buyer_contract2,
            offer_data={'product_id': product2.id})
        offer2 = Offer.objects.get(name=offer_contract2.name)

        # Test Buyer Contract Priority Ordering
        degree_level_filtered_response = self.c.get('/api/search/', self.search_data)

        # Assert that Degree Level match returns correct offers
        self.assertEqual(
            degree_level_filtered_response.json(),
            {'brands': [{
                'brand_id': self.brand.pk,
                'brand_name': self.brand.name,
                'buyer_contracts': [{
                    'contract_id': self.buyer_contract.pk,
                    'contract_name': self.buyer_contract.name,
                    'client': self.buyer_contract.client.pk,
                    'parent': self.buyer_contract.parent,
                    'buyer_group': self.buyer_contract.buyer_group,
                    'revenue_method': self.buyer_contract.revenue_method,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': self.offer_contract.pk,
                        'contract_name': self.offer_contract.name,
                        'parent': self.offer_contract.parent.pk,
                        'offers': [{
                            'offer_id': self.offer.pk,
                            'offer_name': self.offer.name,
                            'product_group': {
                                'id': self.offer.product.product_group.pk,
                                'name': self.offer.product.product_group.name,
                                'short_description':
                                    self.offer.product.product_group.short_description,
                                'is_online':
                                    self.offer.product.product_group.campus.is_online,
                                'address1':
                                    self.offer.product.product_group.campus.address1,
                                'address2':
                                    self.offer.product.product_group.campus.address2,
                                'city':
                                    self.offer.product.product_group.campus.city,
                                'state':
                                    self.offer.product.product_group.campus.state,
                                'postal_code':
                                    self.offer.product.product_group.campus.postal_code,
                                'phone_type':
                                    self.offer.product.product_group.campus.phone_type,
                                'phone_number':
                                    self.offer.product.product_group.campus.phone_number,
                                'phone_extension':
                                    self.offer.product.product_group.campus.phone_extension,
                                'description':
                                    self.offer.product.product_group.campus.description,
                                'brand':
                                    self.offer.product.product_group.brand.pk
                            },
                            'product': {
                                'id': self.offer.product.pk,
                                'name': self.offer.product.name,
                                'short_description':
                                    self.offer.product.short_description,
                                'description':
                                    self.offer.product.educationproduct.description,
                                'product_group':
                                    self.offer.product.product_group.pk,
                                'area_of_interest':
                                    self.offer.product.educationproduct.area_of_interest,
                                'degree_level':
                                    self.offer.product.educationproduct.degree_level
                            }
                        }]
                    }]
                }]
            }, {
                'brand_id': brand2.pk,
                'brand_name': brand2.name,
                'buyer_contracts': [{
                    'contract_id': buyer_contract2.pk,
                    'contract_name': buyer_contract2.name,
                    'client': buyer_contract2.client.pk,
                    'parent': buyer_contract2.parent,
                    'buyer_group': buyer_contract2.buyer_group,
                    'revenue_method': buyer_contract2.revenue_method,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': offer_contract2.pk,
                        'contract_name': offer_contract2.name,
                        'parent': offer_contract2.parent.pk,
                        'offers': [{
                            'offer_id': offer2.pk,
                            'offer_name': offer2.name,
                            'product_group': {
                                'id': offer2.product.product_group.pk,
                                'name': offer2.product.product_group.name,
                                'short_description':
                                    offer2.product.product_group.short_description,
                                'is_online':
                                    offer2.product.product_group.campus.is_online,
                                'address1':
                                    offer2.product.product_group.campus.address1,
                                'address2':
                                    offer2.product.product_group.campus.address2,
                                'city':
                                    offer2.product.product_group.campus.city,
                                'state':
                                    offer2.product.product_group.campus.state,
                                'postal_code':
                                    offer2.product.product_group.campus.postal_code,
                                'phone_type':
                                    offer2.product.product_group.campus.phone_type,
                                'phone_number':
                                    offer2.product.product_group.campus.phone_number,
                                'phone_extension':
                                    offer2.product.product_group.campus.phone_extension,
                                'description':
                                    offer2.product.product_group.campus.description,
                                'brand':
                                    offer2.product.product_group.brand.pk
                            },
                            'product': {
                                'id': offer2.product.pk,
                                'name': offer2.product.name,
                                'short_description':
                                    offer2.product.short_description,
                                'description':
                                    offer2.product.educationproduct.description,
                                'product_group':
                                    offer2.product.product_group.pk,
                                'area_of_interest':
                                    offer2.product.educationproduct.area_of_interest,
                                'degree_level':
                                    offer2.product.educationproduct.degree_level
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 2,
                'num_offers': 2,
                'errors': [],
                'external_results': []
            })


class SearchFullTest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.world = Location.objects.create(name='Earth', code='earth',
                                             scope=location_constants.SCOPE_PLANET)
        self.state = Location.objects.create(
            name='Utah', code='ut', world=self.world,
            scope=location_constants.SCOPE_REGION
        )
        self.city = Location.objects.create(
            name='Salt Lake City', code='salt lake city',
            parent=self.state, world=self.world,
            scope=location_constants.SCOPE_CITY
        )
        self.postal_code = Location.objects.create(
            name='84105', code='84105', parent=self.city,
            scope=location_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        # create client
        self.client = ClientModel.objects.create(
            name='Gragg Advertising', slug='gragg-advertising')

        # create channel
        self.channel = Channel.objects.create(name='my channel')

        # create buyer_group
        self.buyer_group = BuyerGroup.objects.create(name='Salt Lake City')

        # create buyer_contract w/ geo/channel/caps/
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Keiser University',
            buyer_group=self.buyer_group, vertical=self.vertical)
        self.buyer_contract.geo.locations.add(self.postal_code)
        self.buyer_contract.geo.save()
        self.buyer_contract.channels.add(self.channel)
        #self.buyer_contract.caps = []

        # create buyer delivery (revenue_method)
        self.buyer_delivery = BuyerDelivery.objects.create(
            type='HttpPostDelivery', response_parser='Proton',
            target='http://staging-web1.aws.nihosts.net:3000/api/v1/lead/submit/',
            buyer_contract=self.buyer_contract)
        self.buyer_contract.revenue_method = self.buyer_delivery
        self.buyer_contract.save()

        # create partner_contract w/ campaign. create brand, product_group and
        # aoi/degree_level
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah', channel=self.channel)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(
            name='Keiser University', alias='ku', short_description='testing',
            website='www.testbrand.com')
        self.product_group = Campus.objects.create(
            name='Fort Myers', short_description='testing',
            brand=self.brand, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)
        self.area_of_interest = search_constants.AREAS_OF_INTEREST[8][0]
        self.area_of_interest2 = search_constants.AREAS_OF_INTEREST[1][0]
        self.degree_level = search_constants.DEGREE_LEVEL[0][0]
        self.degree_level2 = search_constants.DEGREE_LEVEL[1][0]

        # create pricing_tier_group and pricing_tier
        self.pricing_tier_group = PricingTierGroup.objects.create(
            name='Pricing Tier A')
        self.pricing_tier = PricingTier.objects.create(
            pricing_tier_group=self.pricing_tier_group, lower_bound=5.50,
            upper_bound=15.25, payout=8.00)

        # create buyer/partner contract relation (suppressions)
        self.contract_relation = ContractRelation.objects.create(
            suppressed=False, buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
            pricing_tier_group=self.pricing_tier_group)

        # create product and offer
        self.product = EducationProduct.objects.create(
            name='Associate of Arts in Accounting',
            short_description='testing', description='testing',
            product_group=self.product_group, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest)
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Associate of Arts in Accounting',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)

        # create form
        self.form = Form.objects.create()
        self.base_text_field = BaseTextField.objects.create(
            name='text-field-1', label='Base Text Field 1',
            description='Base Text Field 1',
            type=form_constants.FIELD_TYPE_TEXT)
        self.text_field = TextField.objects.create(
            base_field=self.base_text_field, form=self.form, order=0,
            label='Text Field 1', mapping='text_field_1',
            type=form_constants.FIELD_TYPE_TEXT, required=False)
        self.base_option_field = BaseOptionField.objects.create(
            name='option-field-1', label='Option Field 1',
            description='Option Field 1',
            type=form_constants.FIELD_TYPE_SELECT)
        self.base_option1 = BaseOption.objects.create(
            field=self.base_option_field, label="Base Option 1",
            value="base-option-1", order=0)
        self.base_option2 = BaseOption.objects.create(
            field=self.base_option_field, label="Base Option 2",
            value="base-option-2", order=1)
        self.option_field = OptionField.objects.create(
            base_field=self.base_option_field, form=self.form, order=1,
            label='Option Field 1', mapping='option_field_1',
            type=form_constants.FIELD_TYPE_SELECT, required=False)
        self.option1 = Option.objects.create(
            field=self.option_field, base_option=self.base_option1,
            label='Option 1', mapping='option1')
        self.option2 = Option.objects.create(
            field=self.option_field, base_option=self.base_option2,
            label='Option 2', mapping='option2', scrub=True)
        self.buyer_contract.form = self.form
        self.buyer_contract.save()

        # create User
        self.user = User.objects.create_user(
            email='test_admin@gmail.com', first_name='admin', last_name='test',
            password='test')
        self.search_data = {
            'email': self.user.email,
            'campaign': self.campaign.code,
            'vertical': contract_constants.VERTICAL_EDUCATION,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'phone': '3854206969',
            'address': '123 tall st',
            'postal_code': self.postal_code.code,
            'city': self.postal_code.parent.code,
            'state': self.postal_code.parent.parent.code,
            'education_level': 'some_college',
            'hs_grad_year': 2014,
            'birthdate': '09/08/1995',
            'gender': 'M',
            'learning_location_preference': 'both',
            'start_date': 'less_than_1_month',
            'how_likely_to_enroll': 'very_likely',
            'area_of_interest': self.area_of_interest,
            'degree_level': self.degree_level
        }
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_full_implementation(self):

        full_implementation_response = self.c.get('/api/search/', self.search_data)

        form_fields = []
        for i, field in enumerate(self.buyer_contract.fields):
            if field.type == form_constants.FIELD_TYPE_SELECT or field.type == form_constants.FIELD_TYPE_RADIO:
                form_fields.append({
                    'id': field.optionfield.pk,
                    'options': [],
                    'inactive_options': [],
                    'contract': field.optionfield.contract,
                    'label': field.optionfield.label,
                    'mapping': field.optionfield.mapping,
                    'order': field.optionfield.order,
                    'deliver': field.optionfield.deliver,
                    'type': field.optionfield.type,
                    'form': field.optionfield.form.pk,
                    'base_field': field.optionfield.base_field.pk,
                    'required': field.optionfield.required
                })
                for option in field.optionfield.options.all():
                    form_fields[i]['options'].append({
                        'id': option.pk,
                        'base_option': {
                            'id': option.base_option.pk,
                            'label': option.base_option.label,
                            'value': option.base_option.value,
                            'order': option.base_option.order,
                            'field': option.base_option.field.pk
                        },
                        'order': option.order,
                        'label': option.label,
                        'mapping': option.mapping,
                        'scrub': option.scrub,
                        'hide': option.hide,
                        'field': option.field.pk
                    })
            else:
                form_fields.append({
                    'id': field.textfield.pk,
                    'contract': field.textfield.contract,
                    'label': field.textfield.label,
                    'mapping': field.textfield.mapping,
                    'order': field.textfield.order,
                    'deliver': field.textfield.deliver,
                    'type': field.textfield.type,
                    'form': field.textfield.form.pk,
                    'base_field': field.textfield.base_field.pk,
                    'required': field.textfield.required
                })

        self.assertEqual(
            full_implementation_response.json(),
            {'brands': [{
                'brand_id': self.brand.pk,
                'brand_name': self.brand.name,
                'buyer_contracts': [{
                    'contract_id': self.buyer_contract.pk,
                    'contract_name': self.buyer_contract.name,
                    'client': self.buyer_contract.client.pk,
                    'parent': self.buyer_contract.parent,
                    'buyer_group': self.buyer_contract.buyer_group.pk,
                    'revenue_method': self.buyer_contract.revenue_method.pk,
                    'fields': form_fields,
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': self.offer_contract.pk,
                        'contract_name': self.offer_contract.name,
                        'parent': self.offer_contract.parent.pk,
                        'offers': [{
                            'offer_id': self.offer.pk,
                            'offer_name': self.offer.name,
                            'product_group': {
                                'id': self.offer.product.product_group.pk,
                                'name': self.offer.product.product_group.name,
                                'short_description': self.offer.product.product_group.short_description,
                                'is_online': self.offer.product.product_group.campus.is_online,
                                'address1': self.offer.product.product_group.campus.address1,
                                'address2': self.offer.product.product_group.campus.address2,
                                'city': self.offer.product.product_group.campus.city,
                                'state': self.offer.product.product_group.campus.state,
                                'postal_code': self.offer.product.product_group.campus.postal_code,
                                'phone_type': self.offer.product.product_group.campus.phone_type,
                                'phone_number': self.offer.product.product_group.campus.phone_number,
                                'phone_extension': self.offer.product.product_group.campus.phone_extension,
                                'description': self.offer.product.product_group.campus.description,
                                'brand': self.offer.product.product_group.brand.pk
                            },
                            'product': {
                                'id': self.offer.product.pk,
                                'name': self.offer.product.name,
                                'short_description': self.offer.product.short_description,
                                'description': self.offer.product.educationproduct.description,
                                'product_group': self.offer.product.product_group.pk,
                                'area_of_interest': self.offer.product.educationproduct.area_of_interest,
                                'degree_level': self.offer.product.educationproduct.degree_level
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 1,
                'num_offers': 1,
                'errors': [],
                'external_results': []
            }
        )


class SearchCompleteOfferContentTest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.world = Location.objects.create(name='Earth', code='earth',
                                             scope=location_constants.SCOPE_PLANET)
        self.postal_code = Location.objects.create(
            name='84105', code='84105', scope=location_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        # create client
        self.client = ClientModel.objects.create(
            name='Gragg Advertising', slug='gragg-advertising')

        # create channel
        self.channel = Channel.objects.create(name='my channel')

        # create buyer_group
        self.buyer_group = BuyerGroup.objects.create(name='Salt Lake City')

        # create buyer_contract w/ geo/channel/caps/
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Keiser University',
            buyer_group=self.buyer_group, vertical=self.vertical)
        self.buyer_contract.geo.locations.add(self.postal_code)
        self.buyer_contract.geo.save()
        self.buyer_contract.channels.add(self.channel)
        #self.buyer_contract.caps = []

        # create buyer delivery (revenue_method)
        self.buyer_delivery = BuyerDelivery.objects.create(
            type='HttpPostDelivery', response_parser='Proton',
            target='http://staging-web1.aws.nihosts.net:3000/api/v1/lead/submit/',
            buyer_contract=self.buyer_contract)
        self.buyer_contract.revenue_method = self.buyer_delivery
        self.buyer_contract.save()

        # create partner_contract w/ campaign. create brand, product_group and
        # aoi/degree_level
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah', channel=self.channel)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(
            name='Keiser University', alias='ku', short_description='testing',
            website='www.testbrand.com')
        self.product_group = Campus.objects.create(
            name='Fort Myers', short_description='testing',
            brand=self.brand, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)
        self.area_of_interest = search_constants.AREAS_OF_INTEREST[0]
        self.area_of_interest2 = search_constants.AREAS_OF_INTEREST[1]
        self.degree_level = search_constants.DEGREE_LEVEL[0]
        self.degree_level2 = search_constants.DEGREE_LEVEL[1]

        # create pricing_tier_group and pricing_tier
        self.pricing_tier_group = PricingTierGroup.objects.create(
            name='Pricing Tier A')
        self.pricing_tier = PricingTier.objects.create(
            pricing_tier_group=self.pricing_tier_group, lower_bound=5.50,
            upper_bound=15.25, payout=8.00)

        # create buyer/partner contract relation (suppressions)
        self.contract_relation = ContractRelation.objects.create(
            suppressed=False, buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract,
            pricing_tier_group=self.pricing_tier_group)

        # create product and offer
        self.product = EducationProduct.objects.create(
            name='Associate of Arts in Accounting',
            short_description='testing', description='testing',
            product_group=self.product_group, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest)
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Associate of Arts in Accounting',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)

        # create form
        self.form = Form.objects.create()
        self.base_text_field = BaseTextField.objects.create(
            name='text-field-1', label='Base Text Field 1',
            description='Base Text Field 1',
            type=form_constants.FIELD_TYPE_TEXT)
        self.text_field = TextField.objects.create(
            base_field=self.base_text_field, form=self.form, order=0,
            label='Text Field 1', mapping='text_field_1',
            type=form_constants.FIELD_TYPE_TEXT)
        self.base_option_field = BaseOptionField.objects.create(
            name='option-field-1', label='Option Field 1',
            description='Option Field 1',
            type=form_constants.FIELD_TYPE_SELECT)
        self.base_option1 = BaseOption.objects.create(
            field=self.base_option_field, label="Base Option 1",
            value="base-option-1", order=0)
        self.base_option2 = BaseOption.objects.create(
            field=self.base_option_field, label="Base Option 2",
            value="base-option-2", order=1)
        self.option_field = OptionField.objects.create(
            base_field=self.base_option_field, form=self.form, order=1,
            label='Option Field 1', mapping='option_field_1',
            type=form_constants.FIELD_TYPE_SELECT)
        self.option1 = Option.objects.create(
            field=self.option_field, base_option=self.base_option1,
            label='Option 1', mapping='option1')
        self.option2 = Option.objects.create(
            field=self.option_field, base_option=self.base_option2,
            label='Option 2', mapping='option2', scrub=True)
        self.buyer_contract.form = self.form
        self.buyer_contract.save()

        # self.search_data = {
        #     'email': self.user.email,
        #     'campaign': self.campaign.code,
        #     'vertical': contract_constants.VERTICAL_EDUCATION,
        #     'first_name': self.user.first_name,
        #     'last_name': self.user.last_name,
        #     'phone': '3854206969',
        #     'address': '123 tall st',
        #     'postal_code': self.postal_code.code,
        #     'city': self.postal_code.parent.code,
        #     'state': self.postal_code.parent.parent.code,
        #     'education_level': 'some_college',
        #     'hs_grad_year': 2014,
        #     'birthdate': '09/08/1995',
        #     'gender': 'M',
        #     'learning_location_preference': 'both',
        #     'start_date': 'less_than_1_month',
        #     'how_likely_to_enroll': 'very_likely',
        #     'area_of_interest': self.area_of_interest,
        #     'degree_level': self.degree_level
        # }

        # create User
        self.user = User.objects.create_user(
            email='test_admin@gmail.com', first_name='admin', last_name='test',
            password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_complete_offer_content_api(self):
        offer = Offer.objects.last()
        complete_offer_content_response = self.c.get(
            '/api/search/complete-offer/',
            data={'offer_id': offer.pk, 'campaign_code': self.campaign.code})
        self.assertEqual(
            complete_offer_content_response.json(),
            {
                "offer_content": {
                    "id": offer.pk,
                    "brand": {
                        "id": offer.product.product_group.brand.pk,
                        "banners": [banner for banner in offer.product.product_group.brand.banners.all()],
                        "logos": [logo for logo in offer.product.product_group.brand.logos.all()],
                        "name": offer.product.product_group.brand.name,
                        "short_description": offer.product.product_group.brand.short_description,
                        "alias": offer.product.product_group.brand.alias,
                        "website": offer.product.product_group.brand.website
                    },
                    "product_group": {
                        "id": offer.product.product_group.campus.pk,
                        "banners": [banner for banner in offer.product.product_group.campus.banners.all()],
                        "logos": [logo for logo in offer.product.product_group.campus.logos.all()],
                        "name": offer.product.product_group.campus.name,
                        "short_description": offer.product.product_group.campus.short_description,
                        "is_online": offer.product.product_group.campus.is_online,
                        "address1": offer.product.product_group.campus.address1,
                        "address2": offer.product.product_group.campus.address2,
                        "city": offer.product.product_group.campus.city,
                        "state": offer.product.product_group.campus.state,
                        "postal_code": offer.product.product_group.campus.postal_code,
                        "phone_type": offer.product.product_group.campus.phone_type,
                        "phone_number": offer.product.product_group.campus.phone_number,
                        "phone_extension": offer.product.product_group.campus.phone_extension,
                        "description": offer.product.product_group.campus.description,
                        "brand": offer.product.product_group.brand.pk
                    },
                    "product": {
                        "id": offer.product.educationproduct.pk,
                        "name": offer.product.educationproduct.name,
                        "short_description": offer.product.educationproduct.short_description,
                        "description": offer.product.educationproduct.description,
                        "product_group": offer.product.educationproduct.product_group.pk,
                        "area_of_interest": offer.product.educationproduct.area_of_interest,
                        "degree_level": offer.product.educationproduct.degree_level
                    },
                    "name": offer.name,
                    "contract": offer.contract.pk
                },
                "offer_form": {
                    "id": offer.contract.form.pk,
                    "buyer_contract": None,
                    "offer_contract": offer.contract.pk,
                    "fields": [field for field in offer.contract.form.fields.all()],
                    "injected_fields": [injected_field for injected_field in offer.contract.form.injected_fields.all()],
                    "additional_form_content_tcpa": [additional_form_content for additional_form_content in offer.contract.form.additional_form_content_tcpa.all()]
                },
                "offer_meta": {
                    "brand_id": offer.product.product_group.brand.pk,
                    "brand_name": offer.product.product_group.brand.name,
                    "contract_id": offer.contract.pk,
                    "contract_priority": offer.contract.priority,
                    "display_name": offer.contract.name,
                    "is_capped": offer.contract.is_capped()[0],
                    "offer_id": offer.pk,
                    "offer_name": offer.name,
                    "offer_url": offer.contract.parent.offer_url_template,
                    "ppl": offer.contract.parent.rpl,
                    "product_id": offer.product.pk,
                    "status": offer.contract.status,
                    "vertical_id": offer.contract.parent.vertical.id
                }
            }
        )
