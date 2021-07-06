import copy
import os
import time

from datetime import datetime
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from elasticmock import elasticmock

from accounts.models import User
from buyers.exceptions import ContractGeoNotAllowedException
from buyers.models import BuyerContract, Offer, OfferContract
from contracts import constants as contract_constants
from contracts.models import Vertical
from clients.models import Client
from geos.elastic.elasticsearch_wrapper import ElasticSearchWrapper
from geos.models import Geo
from locations import constants as location_constants
from locations.models import Location
from neutron.utils import chunk
from partners.models import Campaign, Channel, PartnerContract, \
    PricingTierGroup, PricingTier
from products.models.core_models import Brand
from products.models.education_models import Campus, EducationProduct
from search import constants as search_constants


class GeoModelMethodTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=location_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.location1 = Location.objects.create(
            name='10010', code='10010',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        self.client1 = Client.objects.create(name='Client1', slug='client1')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None, vertical=self.vertical)

    def test_get_locations_by_codes(self):
        locations = Geo.get_locations_by_codes([self.location1.code])

        self.assertEqual(locations.first(), self.location1)

    def test_save_locations(self):
        geo = Geo.objects.first()
        geo.save_locations([self.location1])

        self.assertEqual(geo.locations.first(), self.location1)


class GeoSaveTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=location_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.location1 = Location.objects.create(
            name='10010', code='10010',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)
        self.location2 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.earth,
            world=self.earth)

        self.client1 = Client.objects.create(name='Client1', slug='client1')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None, vertical=self.vertical)
        self.buyer_contract2 = BuyerContract.objects.create(
            name='BuyerContract2', client=self.client1,
            parent=self.buyer_contract1, vertical=self.vertical)

    def test_adding_location(self):
        self.buyer_contract1.geo.locations.add(self.location1)
        self.buyer_contract1.geo.save()

        self.assertEqual(self.buyer_contract1.geo.locations.first(),
                         self.location1)

        self.buyer_contract2.geo.locations.add(self.location2)

        with self.assertRaises(ContractGeoNotAllowedException):
            self.buyer_contract2.geo.save()


class GeoVendabilityTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=location_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.client1 = Client.objects.create(name='Client1', slug='client1')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.channel = Channel.objects.create(name='Testing Channel')
        self.pricing_tier_group = PricingTierGroup.objects.create(
            name='Testing Pricing Tier Group')
        self.pricing_tier = PricingTier.objects.create(
            pricing_tier_group=self.pricing_tier_group, lower_bound=12,
            upper_bound=15, payout=5)
        self.pc1 = PartnerContract.objects.create(name='PartnerContract1',
                                                  client=self.client1,
                                                  parent=None,
                                                  channel=self.channel)
        self.campaign1 = Campaign.objects.create(contract=self.pc1,
                                                 name='Campaign1',
                                                 code='campaign1')
        self.state = Location.objects.create(
            name='Utah', code='ut', world=self.earth,
            scope=location_constants.SCOPE_REGION
        )
        self.city = Location.objects.create(
            name='Salt Lake City', code='salt lake city',
            parent=self.state, world=self.earth,
            scope=location_constants.SCOPE_CITY
        )
        self.postal_code = Location.objects.create(
            name='84105', code='84105', parent=self.city,
            scope=location_constants.SCOPE_POSTAL_CODE,
            world=self.earth)

        self.area_of_interest = search_constants.AREAS_OF_INTEREST[0][0]
        self.degree_level = search_constants.DEGREE_LEVEL[0][0]
        
        self.search_data = {
            'email': user.email,
            'campaign': self.campaign1.code,
            'vertical': contract_constants.VERTICAL_EDUCATION,
            'first_name': user.first_name,
            'last_name': user.last_name,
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

    def test_failed_geo_vendability(self):
        new_york_state = Location.objects.create(
            name='New York', code='ny', world=self.earth,
            scope=location_constants.SCOPE_REGION)
        new_york_city = Location.objects.create(
            name='New York', code='new york',
            world=self.earth, parent=new_york_state,
            scope=location_constants.SCOPE_CITY)
        new_york_zip = Location.objects.create(
            name='10010', code='10010',
            scope=location_constants.SCOPE_POSTAL_CODE,
            parent=new_york_city, world=self.earth)

        data = copy.deepcopy(self.search_data)
        data['campaign'] = self.campaign1.code
        data['postal_code'] = new_york_zip.code
        data['city'] = new_york_city.code
        data['state'] = new_york_state.code

        failed_geo_vendability_response = self.c.get(
            '/api/search/', data=self.search_data)

        self.assertEqual(
            failed_geo_vendability_response.json(),
            {
                'brands': [],
                'num_brands': 0,
                'num_offers': 0,
                'errors': [],
                'external_results': []
            }
        )

    def test_base_geo_vendability(self):
        salt_lake_zip = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE,
            parent=self.city, world=self.earth)

        bc1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1,
            parent=None, vertical=self.vertical)

        bc1.channels.add(self.channel)
        bc1.geo.locations.add(salt_lake_zip)

        brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')

        campus = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=brand, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)

        product1 = EducationProduct.objects.create(
            name='Product1', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            product_group=campus, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest, description='testing')
        offer_contract = OfferContract.objects.create(
            client=self.client1, name='Offer1', parent=bc1,
            offer_data={'product_id': product1.id})
        offer = Offer.objects.get(name=offer_contract.name)

        data = copy.deepcopy(self.search_data)
        data['postal_code'] = salt_lake_zip.code
        data['city'] = self.city.code
        data['state'] = self.state.code

        base_geo_vendability_response = self.c.get(
            '/api/search/', data=data)

        self.assertEqual(
            base_geo_vendability_response.json(),
            {'brands': [{
                'brand_id': brand.pk,
                'brand_name': brand.name,
                'buyer_contracts': [{
                    'contract_id': bc1.pk,
                    'contract_name': bc1.name,
                    'client': bc1.client.pk,
                    'parent': bc1.parent,
                    'buyer_group': bc1.buyer_group,
                    'revenue_method': bc1.revenue_method,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': offer_contract.pk,
                        'contract_name': offer_contract.name,
                        'parent': offer_contract.parent.pk,
                        'offers': [{
                            'offer_id': offer.pk,
                            'offer_name': offer.name,
                            'product_group': {
                                'id': offer.product.product_group.pk,
                                'name': offer.product.product_group.name,
                                'short_description': offer.product.product_group.short_description,
                                'is_online': offer.product.product_group.campus.is_online,
                                'address1': offer.product.product_group.campus.address1,
                                'address2': offer.product.product_group.campus.address2,
                                'city': offer.product.product_group.campus.city,
                                'state': offer.product.product_group.campus.state,
                                'postal_code': offer.product.product_group.campus.postal_code,
                                'phone_type': offer.product.product_group.campus.phone_type,
                                'phone_number': offer.product.product_group.campus.phone_number,
                                'phone_extension': offer.product.product_group.campus.phone_extension,
                                'description': offer.product.product_group.campus.description,
                                'brand': offer.product.product_group.brand.pk
                            },
                            'product': {
                                'id': offer.product.pk,
                                'name': offer.product.name,
                                'short_description': offer.product.short_description,
                                'description': offer.product.product_group.campus.description,
                                'product_group': offer.product.product_group.pk,
                                'area_of_interest': offer.product.educationproduct.area_of_interest,
                                'degree_level': offer.product.educationproduct.degree_level
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 1,
                'num_offers': 1,
                'errors': [],
                'external_results': []
            })

    def test_nested_contract_geo_vendability(self):
        location3 = Location.objects.create(
            name='84103', code='84103',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.city,
            world=self.earth)

        bc2 = BuyerContract.objects.create(
            name='BuyerContract2', client=self.client1, parent=None, vertical=self.vertical)
        bc2.channels.add(self.channel)
        bc3 = BuyerContract.objects.create(
            name='BuyerContract3', client=self.client1, parent=bc2, vertical=self.vertical)
        bc3.channels.add(self.channel)
        bc3.geo.locations.add(location3)

        brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')

        campus = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=brand, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)

        product2 = EducationProduct.objects.create(
            name='Product2', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            product_group=campus, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest, description='testing')
        offer_contract = OfferContract.objects.create(
            client=self.client1, name='Offer2', parent=bc3,
            offer_data={'product_id': product2.id})
        offer = Offer.objects.get(name=offer_contract.name)
        data = copy.deepcopy(self.search_data)
        data['postal_code'] = location3.code


        nested_contract_geo_vendability_response = self.c.get(
            '/api/search/', data=data)

        self.assertEqual(
            nested_contract_geo_vendability_response.json(),
            {'brands': [{
                'brand_id': brand.pk,
                'brand_name': brand.name,
                'buyer_contracts': [{
                    'contract_id': bc3.pk,
                    'contract_name': bc3.name,
                    'client': bc3.client.pk,
                    'parent': bc3.parent.pk,
                    'buyer_group': bc3.buyer_group,
                    'revenue_method': bc3.revenue_method,
                    'fields': [],
                    'is_capped': [False, []],
                    'offer_contracts': [{
                        'contract_id': offer_contract.pk,
                        'contract_name': offer_contract.name,
                        'parent': offer_contract.parent.pk,
                        'offers': [{
                            'offer_id': offer.pk,
                            'offer_name': offer.name,
                            'product_group': {
                                'id': offer.product.product_group.pk,
                                'name': offer.product.product_group.name,
                                'short_description': offer.product.product_group.short_description,
                                'is_online': offer.product.product_group.campus.is_online,
                                'address1': offer.product.product_group.campus.address1,
                                'address2': offer.product.product_group.campus.address2,
                                'city': offer.product.product_group.campus.city,
                                'state': offer.product.product_group.campus.state,
                                'postal_code': offer.product.product_group.campus.postal_code,
                                'phone_type': offer.product.product_group.campus.phone_type,
                                'phone_number': offer.product.product_group.campus.phone_number,
                                'phone_extension': offer.product.product_group.campus.phone_extension,
                                'description': offer.product.product_group.campus.description,
                                'brand': offer.product.product_group.brand.pk
                            },
                            'product': {
                                'id': offer.product.pk,
                                'name': offer.product.name,
                                'short_description': offer.product.short_description,
                                'description': offer.product.product_group.campus.description,
                                'product_group': offer.product.product_group.pk,
                                'area_of_interest': offer.product.educationproduct.area_of_interest,
                                'degree_level': offer.product.educationproduct.degree_level
                            }
                        }]
                    }]
                }]
            }], 'num_brands': 1,
                'num_offers': 1,
                'errors': [],
                'external_results': []
            })


class GeoApiTest(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=location_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.client1 = Client.objects.create(name='Client1', slug='client1')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)

        self.location1 = Location.objects.create(
            name='United States', code='us',
            scope=location_constants.SCOPE_COUNTRY, parent=self.earth,
            world=self.earth)
        self.location2 = Location.objects.create(
            name='Utah', code='ut',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        self.location3 = Location.objects.create(
            name='Salt Lake City', code='salt lake city',
            scope=location_constants.SCOPE_CITY, parent=self.location2,
            world=self.earth)
        self.location4 = Location.objects.create(
            name='Sandy', code='sandy',
            scope=location_constants.SCOPE_CITY, parent=self.location2,
            world=self.earth)
        self.location5 = Location.objects.create(
            name='Alabama', code='al',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        self.location6 = Location.objects.create(
            name='Autaugaville', code='autaugaville',
            scope=location_constants.SCOPE_CITY, parent=self.location5,
            world=self.earth)
        self.location7 = Location.objects.create(
            name='Billingsley', code='billingsley',
            scope=location_constants.SCOPE_CITY, parent=self.location5,
            world=self.earth)
        self.add_locations_api = '/api/geo-add-locations/'
        self.remove_locations_api = '/api/geo-remove-locations/'
        self.download_locations_api = '/api/geo-download-locations/'
        self.search_locations_api = '/api/geo-search-locations/'
        self.get_inherited_location_contracts_api = '/api/geo-get-inherited-location-contracts/'

    def test_flat_list_add_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location3 = Location.objects.create(
            name='California', code='ca',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        locations_flat_list = '{},{},{}'.format(location1.code,
                                                location2.code,
                                                location3.code)
        add_locations_response = self.c.post(self.add_locations_api, {
            'geos': [bc1.geo.pk],
            'locations': locations_flat_list
        })

        self.assertEqual(
            add_locations_response.json(),
            {
                'valid_locations': [
                    {'code': location1.code, 'name': location1.name},
                    {'code': location2.code, 'name': location2.name},
                    {'code': location3.code, 'name': location3.name}
                ],
                'invalid_locations': [],
                'inherited_locations': []
            }
        )

    def test_nuke_replace_add_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location3 = Location.objects.create(
            name='California', code='ca',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        location4 = Location.objects.create(
            name='Texas', code='tx', scope=location_constants.SCOPE_REGION,
            parent=self.location1, world=self.earth)
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        bc1.geo.locations.add(location1, location2, location3)
        bc1.save()
        bc2 = BuyerContract.objects.create(name='BuyerContract2',
                                           client=self.client1,
                                           parent=bc1, vertical=self.vertical)
        bc2.geo.locations.add(location4)

        nuke_replace_locations_response = self.c.post(
            self.add_locations_api,
            {
                'geos': [bc2.geo.pk, ],
                'locations': location2.code,
                'nuke_replace': True
            })
        bc2.refresh_from_db()

        self.assertEqual(
            nuke_replace_locations_response.json(),
            {
                'valid_locations': [
                    {'code': location2.code, 'name': location2.name}
                ],
                'invalid_locations': [],
                'inherited_locations': []
            }
        )
        self.assertFalse(bc2.toggle_geo_inheritance)

        reactivate_geo_inheritance_response = self.c.post(
            self.add_locations_api,
            {
                'geos': [bc2.geo.pk, ],
                'locations': [],
                'toggle_geo_inheritance': True
            }
        )

        self.assertEqual(
            reactivate_geo_inheritance_response.json(),
            {
                'valid_locations': [],
                'invalid_locations': [],
                'inherited_locations': [
                    {'code': location1.code, 'name': location1.name,
                     'contract_id': bc1.id, 'contract_name': bc1.name},
                    {'code': location2.code, 'name': location2.name,
                     'contract_id': bc1.id, 'contract_name': bc1.name},
                    {'code': location3.code, 'name': location3.name,
                     'contract_id': bc1.id, 'contract_name': bc1.name}
                ]
            }
        )

    def test_city_not_allowed_add_locations(self):
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        locations_flat_list = '{},{},{}'.format(self.location1.code,
                                             self.location3.code,
                                             self.location4.code)
        city_not_allowed_response = self.c.post(self.add_locations_api, {
            'geos': [bc1.geo.pk, ],
            'locations': locations_flat_list
        })
        invalid_locs = [loc.strip() for loc in locations_flat_list.split(',')]
        invalid_locs.sort()

        self.assertEqual(
            city_not_allowed_response.json(),
            {
                "detail": "Please only add locations by State or Postal Code: {}".format(invalid_locs)
            }
        )

    def test_locations_not_in_database(self):
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        locations_flat_list = '999,1000'
        locations_not_in_db_response = self.c.post(self.add_locations_api, {
            'geos': [bc1.geo.pk, ],
            'locations': locations_flat_list
        })
        invalid_location_codes = set(
            loc.strip() for loc in locations_flat_list.split(','))
        invalid_locations = list()
        for invalid_location_code in invalid_location_codes:
            invalid_locations.append({'code': invalid_location_code,
                                      'name': invalid_location_code})
        self.assertEqual(
            locations_not_in_db_response.json(),
            {
                'valid_locations': [],
                'invalid_locations': invalid_locations,
                'inherited_locations': []
            }
        )

    def test_location_not_found_in_geo(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        locations_flat_list = '{}'.format(location1.code)
        self.c.post(self.add_locations_api, {
            'geos': [bc1.geo.pk, ],
            'locations': locations_flat_list
        })

        bc1_has_location = BuyerContract.has_location(bc1, location2)
        self.assertEqual(
            bc1_has_location[1][0].detail,
            "Location {} not found in {} ({})".format(location2.code, bc1.name,
                                                      bc1.pk)
        )

    def test_flat_list_remove_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        bc1.geo.locations.add(location1, location2)
        bc1.save()

        locations_flat_list = '{},{}'.format(location1.code, location2.code)
        remove_locations_response = self.c.post(self.remove_locations_api, {
            'geos': [bc1.geo.pk, ],
            'locations': locations_flat_list
        })

        self.assertEqual(
            remove_locations_response.json(),
            {
                'valid_locations': [
                    {'code': location1.code, 'name': location1.name},
                    {'code': location2.code, 'name': location2.name}
                ],
                'invalid_locations': [],
                'wrong_contract_locations': []
            }
        )

        bc2 = BuyerContract.objects.create(name='BuyerContract2',
                                           client=self.client1,
                                           parent=bc1, vertical=self.vertical)
        locations_flat_list = '{}'.format(location1.code)
        fail_remove_locations_response = self.c.post(
            self.remove_locations_api,
            {
                'geos': [bc2.geo.pk, ],
                'locations': locations_flat_list
            })

        self.assertEqual(
            fail_remove_locations_response.json(),
            {
                'valid_locations': [],
                'invalid_locations': [],
                'wrong_contract_locations': [
                    {'code': location1.code, 'name': location1.name}
                ]
            }
        )

    def test_csv_upload_add_locations(self):
        location1 = Location.objects.create(
            name='36003', code='36003',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location6,
            world=self.earth)
        location2 = Location.objects.create(
            name='36006', code='36006',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location7,
            world=self.earth)
        location3 = Location.objects.create(
            name='Texas', code='tx',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        location4 = Location.objects.create(
            name='77019', code='77019',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=location3,
            world=self.earth)

        filepath = os.path.join(settings.PROJECT_ROOT,
                                'geos/test_add_locs_to_geo.csv')
        csv_content = b'36003\n36006\ntx'
        csv_file = SimpleUploadedFile(name=filepath, content=csv_content,
                                      content_type='text/csv')

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)

        add_csv_upload_locations_response = self.c.post(
            self.add_locations_api, {'geos': [bc1.geo.pk, ],
                                     'csv_file': csv_file})
        self.assertEqual(
            add_csv_upload_locations_response.json(),
            {
                'valid_locations': [
                    {'code': location1.code, 'name': location1.name},
                    {'code': location2.code, 'name': location2.name},
                    {'code': location3.code, 'name': location3.name}
                ],
                'invalid_locations': [],
                'inherited_locations': []
            }
        )
        bc1.refresh_from_db()
        self.assertEqual(
            [location.code for location in bc1.geo.locations.all()],
            [location1.code, location2.code, location3.code, location4.code]
        )

        bc2 = BuyerContract.objects.create(name='BuyerContract2',
                                           client=self.client1,
                                           parent=bc1, vertical=self.vertical)
        filepath = os.path.join(settings.PROJECT_ROOT,
                                'geos/test_add_locs_to_geo.csv')
        csv_content = b'tx'
        csv_file = SimpleUploadedFile(name=filepath, content=csv_content,
                                      content_type='text/csv')

        fail_csv_upload_locations_response = self.c.post(
            self.add_locations_api, {'geos': [bc2.geo.pk, ],
                                     'csv_file': csv_file,
                                     'toggle_geo_inheritance': True})
        inherited_location_texas = bc2.inherited_locations.get(
            code=location3.code)

        self.assertEqual(
            fail_csv_upload_locations_response.json(),
            {
                'valid_locations': [],
                'invalid_locations': [],
                'inherited_locations': [
                    {'code': inherited_location_texas.code,
                     'name': inherited_location_texas.name,
                     'contract_id': inherited_location_texas.contract_id,
                     'contract_name': inherited_location_texas.contract_name}
                ]
            }
        )

    def test_csv_download_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location3 = Location.objects.create(
            name='California', code='ca',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        location4 = Location.objects.create(
            name='Beverly Hills', code='beverly hills',
            scope=location_constants.SCOPE_CITY, parent=location3,
            world=self.earth)
        location5 = Location.objects.create(
            name='90210', code='90210',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=location4,
            world=self.earth)

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        bc1.geo.locations.add(location1, location2, location3, location5)
        bc1.save()

        csv_download_locations_response = self.c.get(
            '{}?geo={}'.format(self.download_locations_api, bc1.geo.pk))
        self.assertEqual(csv_download_locations_response.content,
                         b'\r\n84101\r\n84105\r\n90210\r\n')

    def test_csv_download_failed_locations(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        location2 = Location.objects.create(
            name='84105', code='84105',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        bc1.geo.locations.add(location1, location2)
        bc1.save()

        csv_download_locations_response = self.c.get(
            '{}?geo={}'.format(self.download_locations_api, '50'))
        self.assertEqual(
            csv_download_locations_response.json(),
            {'geo': ['Select a valid choice. That choice is not one of the '
                     'available choices.']}
        )

    def test_geo_search_locations(self):
        location1 = Location.objects.create(
            name='Texas', code='tx',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        location2 = Location.objects.create(
            name='California', code='ca',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        bc1.geo.locations.add(location2)
        bc1.save()
        bc2 = BuyerContract.objects.create(name='BuyerContract2',
                                           client=self.client1,
                                           parent=bc1, vertical=self.vertical)
        bc2.geo.locations.add(self.location2)
        bc2.save()

        geo_search_locations_response = self.c.get(
            '{}?geo={}&locations={},{},{}'.format(
                self.search_locations_api, bc2.geo.pk, self.location2.code,
                location1.code, location2.code))

        inherited_location_utah = bc2.inherited_locations.get(
            code=self.location2.code)
        inherited_location_cali = bc2.inherited_locations.get(
            code=location2.code)

        self.assertEqual(
            geo_search_locations_response.json(),
            {
                "found_locations": [
                    {"code": inherited_location_utah.code,
                     "name": inherited_location_utah.name,
                     "contract_id": inherited_location_utah.contract_id,
                     "contract_name": inherited_location_utah.contract_name},
                    {"code": inherited_location_cali.code,
                     "name": inherited_location_cali.name,
                     "contract_id": inherited_location_cali.contract_id,
                     "contract_name": inherited_location_cali.contract_name}
                ],
                "not_found_locations": [
                    {"code": location1.code, "name": location1.name}
                ],
                "invalid_locations": []
            }
        )

    def test_x_flat_csv_failed_upload(self):
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)

        locations_flat_list = '{}'.format(location1.code)

        Location.objects.create(
            name='36003', code='36003',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location6,
            world=self.earth)

        filepath = os.path.join(settings.PROJECT_ROOT,
                                'geos/test_add_locs_to_geo.csv')
        csv_content = b'36003'
        csv_file = SimpleUploadedFile(name=filepath, content=csv_content,
                                      content_type='text/csv')

        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)

        both_flat_csv_failed_response = self.c.post(
            self.add_locations_api, {'geos': [bc1.geo.pk, ],
                                     'csv_file': csv_file,
                                     'locations': locations_flat_list})
        self.assertEqual(
            both_flat_csv_failed_response.json(),
            {
                'locations': [
                    "Must pass only one of following: ['locations', "
                    "'csv_file']"
                ],
                'csv_file': [
                    "Must pass only one of following: ['locations', "
                    "'csv_file']"
                ]
            }
        )

    def test_x_no_params_failed_upload(self):
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)

        no_params_passed_failed_response = self.c.post(
            self.add_locations_api, {'geos': [bc1.geo.pk, ]})
        self.assertEqual(
            no_params_passed_failed_response.json(),
            {
                'locations': [
                    "Must pass one of following: ['locations', 'csv_file']"
                ],
                'csv_file': [
                    "Must pass one of following: ['locations', 'csv_file']"
                ]
            }
        )

    def test_x_get_inherited_location_contracts(self):
        bc1 = BuyerContract.objects.create(name='BuyerContract1',
                                           client=self.client1,
                                           parent=None, vertical=self.vertical)
        bc2 = BuyerContract.objects.create(name='BuyerContract2',
                                           client=self.client1,
                                           parent=bc1, vertical=self.vertical)
        location1 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE, parent=self.location3,
            world=self.earth)
        bc1.geo.locations.add(location1)
        bc1.save()

        get_geo_inherited_location_contracts_response = self.c.get(
            '{}?geo={}'.format(self.get_inherited_location_contracts_api,
                               bc2.geo.pk))

        self.assertEqual(
            get_geo_inherited_location_contracts_response.json(),
            [
                {'contract_id': bc1.id, 'contract_name': bc1.name}
            ]
        )


class GeoElasticTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None

        self.elastic = ElasticSearchWrapper()

        self.earth = Location.objects.create(
            name='Earth', code='earth',
            scope=location_constants.SCOPE_PLANET, parent=None)
        self.earth.world = self.earth
        self.earth.save()

        self.client1 = Client.objects.create(name='Client1', slug='client1')

        self.location1 = Location.objects.create(
            name='United States', code='us',
            scope=location_constants.SCOPE_COUNTRY, parent=self.earth,
            world=self.earth)
        self.location2 = Location.objects.create(
            name='Utah', code='ut',
            scope=location_constants.SCOPE_REGION, parent=self.location1,
            world=self.earth)
        self.location3 = Location.objects.create(
            name='Salt Lake City', code='salt lake city',
            scope=location_constants.SCOPE_CITY, parent=self.location2,
            world=self.earth)
        self.location4 = Location.objects.create(
            name='84101', code='84101',
            scope=location_constants.SCOPE_POSTAL_CODE,
            parent=self.location3, world=self.earth)

        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.bc1 = BuyerContract.objects.create(
            name='BuyerContract1', client=self.client1, parent=None, vertical=self.vertical)
        self.bc1.geo.locations.add(self.location4)
        self.bc1.save()

    @elasticmock
    def test_reindex_geos(self):
        buyer_contracts = [self.bc1]
        es_docs = []
        for segment in chunk(buyer_contracts, 125):
            es_docs = self.elastic.reindex_buyer_contracts(segment)

        document_location_codes = {
            "code": self.location4.code,
            "region": {
                "code": self.location2.code,
            }
        }

        # elasticsearch needs time to populate the index so that searches work
        time.sleep(10)

        try:
            document = es_docs[0].get('_source')
            self.assertEqual(document_location_codes.get('code'),
                             document.get('code'))
            self.assertEqual(document_location_codes.get('region').get('code'),
                             document.get('region').get('code'))
        except IndexError:
            print('Elasticsearch not given enough time to populate index')

        has_location, location_exception = self.bc1.has_location_elastic(
            self.location4)
        self.assertTrue(has_location)

    @elasticmock
    def test_x_expand_locations(self):
        self.elastic.expand_locations([self.location2])

        locations_dict = {'locations': []}
        for loc_id, location in self.elastic.locations.items():
            locations_dict['locations'].append(
                {'code': location.code, 'scope': location.scope})
        expected_locations = {
            'locations': [
                {'code': 'ut', 'scope': 'region'},
                {'code': '84101', 'scope': 'postal_code'},
                {'code': 'salt lake city', 'scope': 'city'}
            ]
        }

        self.assertEqual(expected_locations, locations_dict)
