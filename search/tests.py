import copy
import datetime
import pytz

from organizations.management.commands.index_orgs import Command
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from buyers.models import BuyerContract, Offer, OfferContract, BuyerGroup
from caps.models import DayCap
from clients.models import Client as ClientModel
from contracts import constants as contract_constants
from contracts.models import ContractRelation, Tag, Vertical
from django.conf import settings
from deliveries.models import BuyerDelivery, BaseDelivery
from forms import constants as form_constants
from forms.models import BaseOptionField, BaseOption, \
    OptionField, Option, BaseTextField, TextField, Form
from locations import constants as location_constants
from locations.models import Location
from kiyote.utils import hash_obj
from partners.models import Campaign, Channel, PartnerContract, \
    PricingTierGroup, PricingTier
from products.constants import typeform_constants
from products.models.core_models import *
from products.models.education_models import *
from search import models as search_models
from search.api.serializers import CompleteOfferContentSerializer, SearchAPISerializer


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
        self.postal_code_84102 = Location.objects.create(
            name='84102', code='84102', parent=self.city,
            scope=location_constants.SCOPE_POSTAL_CODE,
            world=self.world)

        self.client = ClientModel.objects.create(
            name='Powerlifting Gyms', slug='powerlifting-gym')

        self.channel = Channel.objects.create(name='my channel')
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.employment_vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EMPLOYMENT)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms', vertical=self.vertical, status=contract_constants.STATUS_ACTIVE)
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
            client=self.client, name='Meatheads of Utah',
            channel=self.channel, vertical=self.vertical)
        self.contract_relation = ContractRelation.objects.create(
            buyer_contract=self.buyer_contract,
            partner_contract=self.partner_contract)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand = Brand.objects.create(name='Test Brand', alias='TB',
                                          short_description='testing',
                                          website='www.testbrand.com')
        self.product_group = Campus.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand)
        self.product = EducationProduct.objects.create(
            name='Test Product',
            short_description='testing',
            product_group=self.product_group,
            area_of_interest=education_constants.AREAS_OF_INTEREST[8][0],
            degree_level=education_constants.DEGREE_LEVEL[0][0])
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='test offer',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)

        self.parent_search_endpoint = '/api/parent-searches/'

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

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
            'hs_grad_year': 1995,
            'birthdate': '09/08/1995',
            'gender': 'M',
            'learning_location_preference': 'both',
            'start_date': 'less_than_1_month',
            'how_likely_to_enroll': 'very_likely',
            'area_of_interest': education_constants.AREAS_OF_INTEREST[8][0],
            'degree_level': education_constants.DEGREE_LEVEL[0][0],
            'ip_address': '127.0.0.1',
            'leadidtoken': 'EJDKFNDA-AJKSDFNE'
        }

        # ElasticSearch
        if settings.USE_ELASTIC:
            es_command = Command()
            es_command.handle()

    def test_search_api_suppressions(self):
        """Test SearchAPI For ContractSuppressionMixin.is_suppressed"""
        non_suppressed_response = self.c.get('/api/search/', self.search_data)

        # Assert that non suppressed offers return correct response
        offers = {'id': non_suppressed_response.json().get('id'),
                  'offers': [self.offer]}

        expected = SearchAPISerializer(offers).data
        self.assertEqual(non_suppressed_response.json(), expected)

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
        suppressed_response = self.c.get('/api/search/', self.search_data)

        # Assert that suppressed response doesn't return anything
        self.assertFalse(suppressed_response.json()['offers'])

    def test_offer_why(self):
        # Adding new location so location validation passes but geos will not
        Location.objects.create(
            name='84102', code='84102', parent=self.city,
            scope=location_constants.SCOPE_POSTAL_CODE, world=self.world)

        offer_why_endpoint = '/api/search/offer-why/'
        data = copy.deepcopy(self.search_data)

        # Updating search data with new postal NOT included in self.buyer_contract geos
        data['postal_code'] = '84102'
        offer_why_response = self.c.get(offer_why_endpoint, data)
        self.assertEqual(len(offer_why_response.json().get('internal_exceptions').get('buyer_contract')), 1)

        # Create new buyer contract that should throw channel exception - only looking at this contract specifically
        channel_invalid_contract = BuyerContract.objects.create(
            client=self.client, name='Channel Invalid', vertical=self.vertical,
            status=contract_constants.STATUS_ACTIVE)

        channel_invalid_offer_contract = OfferContract.objects.create(
            client=self.client, name='Channel invalid offer contract',
            parent=channel_invalid_contract,
            offer_data={'product_id': self.product.id})

        data['offer_contracts'] = [channel_invalid_contract.id]

        offer_why_response = self.c.get(offer_why_endpoint, data)
        self.assertEqual(len(offer_why_response.json().get('internal_exceptions').get('buyer_contract')), 1)

        # OfferWhy using only parent_search
        parent_search = search_models.ParentSearch.objects.create(
            vertical=self.vertical,
            search_params=self.search_data,
            campaign=self.campaign)
        offer_why_response = self.c.get(offer_why_endpoint, {
            'parent_search': search_models.ParentSearch.objects.last().pk
        })
        self.assertEqual(len(offer_why_response.json()['internal_offers']), 1)
        self.assertEqual(len(offer_why_response.json()['internal_exceptions']['buyer_contract']), 1)
        expected_serialized_offer = {'offer_contract': {'id': self.offer.id, 'name': self.offer.name},
                                     'ancestor_data': [],
                                     'buyer_contract': {'id': self.offer.contract.parent.id,
                                                        'name': self.offer.contract.parent.name},
                                     'client_data': {'id': self.client.id, 'name': self.client.name,
                                                     'slug': self.client.slug}}
        self.assertEqual(offer_why_response.json()['internal_offers'][0], expected_serialized_offer)
        expected_serialized_exception = {'exceptions': [{'title': 'Channel Exception',
                                                         'detail': 'Contract: {}, {} - Client: {} - Contract: {}, {} - Client: {}'.format(
                                                             self.partner_contract.name, self.partner_contract.id,
                                                             self.client.name,
                                                             channel_invalid_contract.name, channel_invalid_contract.id,
                                                             self.client.name)}],
                                         'buyer_contract': {'id': channel_invalid_contract.id,
                                                            'name': channel_invalid_contract.name},
                                         'ancestor_data': [],
                                         'client_data': {'id': self.client.id, 'name': self.client.name,
                                                         'slug': self.client.slug}}
        self.assertEqual(offer_why_response.json()['internal_exceptions']['buyer_contract'][0],
                         expected_serialized_exception)

        # OfferWhy error testing
        offer_why_response = self.c.get(offer_why_endpoint, {'parent_search': '$'})
        expected_response = 'parent_search must be an integer.'
        self.assertEqual(offer_why_response.json(), expected_response)

        offer_why_response = self.c.get(offer_why_endpoint, {
            'parent_search': search_models.ParentSearch.objects.last().pk + 1})
        expected_response = 'Invalid parent_search pk.'
        self.assertEqual(offer_why_response.json(), expected_response)

    def test_typeform_endpoint(self):
        data = typeform_constants.EXAMPLE_TYPEFORM_REQUEST
        data['form_response']['hidden']['campaign'] = self.campaign.code
        response = self.c.post('/api/search/typeform/', data, content_type='application/json')
        self.assertEqual(response.status_code, 200)

    def test_partner_capped(self):
        day_cap = DayCap.objects.create(parent=self.partner_contract.caps, date=datetime.date.today(), limit=0)
        response = self.c.get('/api/search/', self.search_data)
        day_cap.delete()
        self.assertFalse(response.json().get('offers'))

    def test_partner_capped_offer_why(self):
        day_cap = DayCap.objects.create(parent=self.partner_contract.caps, date=datetime.date.today(), limit=0)
        response = self.c.get('/api/search/offer-why/', self.search_data)
        day_cap.delete()
        self.assertFalse(response.json().get('internal_offers'))

    def test_parent_search_api(self):
        # Tests the paginate and filtering of the parent search endpoint
        secondary_campaign = Campaign.objects.create(
            contract=self.partner_contract, name='second',
            code='second')
        parent_search_1 = search_models.ParentSearch.objects.create(
            vertical=self.vertical,
            search_params={'email': 'first@gmail.com'},
            campaign=self.campaign)
        parent_search_2 = search_models.ParentSearch.objects.create(
            vertical=self.vertical,
            search_params={'email': 'second@gmail.com'},
            campaign=secondary_campaign)

        query_data = {
            'start_date': datetime.datetime.now(tz=pytz.UTC) - datetime.timedelta(minutes=20)
        }

        response = self.c.get(path=self.parent_search_endpoint, data=query_data).json()
        self.assertEqual(response['count'], 2)
        query_data.update({'email': 'first@gmail.com'})
        response = self.c.get(path=self.parent_search_endpoint, data=query_data).json()
        self.assertEqual(response['count'], 1)
        self.assertEqual(response['results'][0]['search_params']['email'], parent_search_1.search_params['email'])
        query_data.update({'id': parent_search_2.id})
        response = self.c.get(path=self.parent_search_endpoint, data=query_data).json()
        self.assertEqual(response['count'], 0)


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
        self.employment_vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EMPLOYMENT)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms', priority=3, rpl=10.00, vertical=self.vertical,
            status=contract_constants.STATUS_ACTIVE)
        self.buyer_contract.geo.locations.add(self.postal_code)
        self.buyer_contract.channels.add(self.channel)

        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah',
            channel=self.channel, vertical=self.vertical)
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

        self.area_of_interest = education_constants.AREAS_OF_INTEREST[8][0]
        self.area_of_interest2 = education_constants.AREAS_OF_INTEREST[9][0]
        self.degree_level = education_constants.DEGREE_LEVEL[0][0]
        self.degree_level2 = education_constants.DEGREE_LEVEL[1][0]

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

        # This is for testing is_vendable on buyer_contract
        self.buyer_contract_secondary = BuyerContract.objects.create(client=self.client, name='VASA Fitness',
                                                                     status=contract_constants.STATUS_ACTIVE,
                                                                     vertical=self.vertical
                                                                     )
        self.secondary_contract_relation = ContractRelation.objects.create(
            suppressed=True, buyer_contract=self.buyer_contract_secondary,
            partner_contract=self.partner_contract)

        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test',
                                             is_admin=True)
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
            'degree_level': self.degree_level,
            'ip_address': '127.0.0.1',
            'leadidtoken': 'EJDKFNDA-AJKSDFNE'
        }

        self.search_endpoint = '/api/search/'

        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_sister_brands(self):
        data = copy.deepcopy(self.search_data)
        data['exclude_sister_brands_by_offer_id'] = [self.offer.pk]

        sister_brands_filtered_response = self.c.get('/api/search/', data)

        # Assert that exclude sister brands by offer id excludes correct brand
        self.assertFalse(
            sister_brands_filtered_response.json()['offers'])

    def test_minimum_rpl(self):
        partner_contract = PartnerContract.objects.create(
            client=self.client, name='Testing Corp', channel=self.channel,
            minimum_rpl=12.50, vertical=self.vertical)
        campaign = Campaign.objects.create(
            contract=partner_contract, name='testing-corp-web',
            code='123_testing_corp')

        data = copy.deepcopy(self.search_data)
        data['campaign'] = campaign.code

        minimum_rpl_filtered_response = self.c.get('/api/search/', data)

        # Assert that minimum_rpl check excludes correct buyer_contract
        self.assertFalse(
            minimum_rpl_filtered_response.json()['offers'])

    def test_priority_ordering(self):
        client2 = ClientModel.objects.create(name='Cleaning Worldwide',
                                             slug='cleaning-worldwide')
        buyer_contract2 = BuyerContract.objects.create(
            client=client2, name='Shamwow Inc', priority=1, rpl=15.00, vertical=self.vertical,
            status=contract_constants.STATUS_ACTIVE)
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

        # Test Buyer Contract Priority Ordering
        degree_level_filtered_response = self.c.get('/api/search/', self.search_data)

        # Assert that Degree Level match returns correct offers
        self.assertEqual(
            len(degree_level_filtered_response.json()['offers']), 2)

    def test_employment_vertical_internal_form(self):
        data = copy.deepcopy(self.search_data)
        data.update({'vertical': contract_constants.VERTICAL_EMPLOYMENT})

        response = self.c.get(self.search_endpoint, data)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json().get('work_type'), ['This field is required.'])

    def test_is_vendable_exits_on_param(self):
        # Directly Tests is Vendable for How it Returns exceptions
        # Should exit on channel exception
        vendable, exception = self.buyer_contract_secondary.is_vendable(self.search_data, self.postal_code,
                                                                        self.partner_contract)
        vendable_secondary, all_exceptions = self.buyer_contract_secondary.is_vendable(self.search_data,
                                                                                       self.postal_code,
                                                                                       self.partner_contract,
                                                                                       exit_on_exception=False)
        self.assertFalse(vendable and vendable_secondary)
        self.assertEqual(all_exceptions[0].detail, exception[0].detail)

        self.assertEqual(len(exception), 1)
        self.assertEqual(len(all_exceptions), 2)

    def test_inherited_partner_contract_channel(self):
        new_channel = Channel.objects.create(name='new channel')
        # Create secondary partner contract/campaign - inherits from self.partner_contract
        partner_contract_secondary = PartnerContract.objects.create(
            client=self.client,
            name='Secondary Contract',
            vertical=self.vertical,
            channel=new_channel)
        campaign_secondary = Campaign.objects.create(
            contract=partner_contract_secondary,
            name='child of meatheads')
        # assert that buyer_contract_secondary has no channels
        self.assertFalse(self.buyer_contract_secondary.channels.all())

        # search should have no results at this point
        search_data = copy.deepcopy(self.search_data)
        search_data.update({'campaign': campaign_secondary.code})
        response = self.c.get(self.search_endpoint, search_data)
        self.assertFalse(response.json().get('offers'))

        # make child for partner_contract_secondary
        partner_contract_secondary_child = PartnerContract.objects.create(
            client=self.client,
            name='Child of secondary contract',
            vertical=self.vertical,
            parent=partner_contract_secondary)
        # assert that partner_contract_secondary has inherited channel
        self.assertEqual(partner_contract_secondary_child.inherited_channel,
                         partner_contract_secondary.channel)
        self.assertEqual(partner_contract_secondary_child.inherited_channel, new_channel)

        # add channel to buyer_contract_secondary
        self.buyer_contract_secondary.channels.add(
            partner_contract_secondary_child.inherited_channel)

        # assert channel exists in buyer
        self.buyer_contract_secondary.refresh_from_db()
        self.assertEqual(self.buyer_contract_secondary.channels.first(),
                         partner_contract_secondary_child.inherited_channel)

        # create offer_contract for buyer_contract_secondary
        my_offer_contract = OfferContract.objects.create(
            client=self.client,
            name='my offer',
            parent=self.buyer_contract_secondary,
            offer_data={'product_id': self.product.id})

        # hit search endpoint - buyer contract secondary should now be vendable
        response = self.c.get(self.search_endpoint, search_data)
        json_response = response.json()
        returned_product_id = json_response.get(
            'offers', [])[0].get(
            'product_groups', [])[0].get(
            'products', [])[0].get('id')
        self.assertEqual(returned_product_id, self.product.id)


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

        # create tags
        self.tag1 = Tag.objects.create(name='is_wct')
        self.tag2 = Tag.objects.create(name='my_tag')

        # create buyer_contract w/ geo/channel/caps/tags
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Keiser University',
            buyer_group=self.buyer_group, vertical=self.vertical,
            status=contract_constants.STATUS_ACTIVE)
        self.buyer_contract.geo.locations.add(self.postal_code)
        self.buyer_contract.channels.add(self.channel)
        self.buyer_contract.tags.add(self.tag1)

        # create partner_contract w/ campaign. create brand, product_group and
        # aoi/degree_level
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah',
            channel=self.channel, vertical=self.vertical)
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract, name='powerlift',
            code='123_powerlift')
        self.brand1 = Brand.objects.create(
            name='Keiser University', alias='ku', short_description='testing',
            website='www.testbrand.com')
        self.brand2 = Brand.objects.create(
            name='brand2', alias='b2', short_description='my second brand',
            website='www.testingbrand.fake')
        self.product_group1 = Campus.objects.create(
            name='Fort Myers', short_description='testing',
            brand=self.brand1, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)
        self.product_group2 = Campus.objects.create(
            name='campus 2', short_description='my second campus',
            brand=self.brand1, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)
        self.product_group3 = Campus.objects.create(
            name='campus 3', short_description='my thrid campus',
            brand=self.brand2, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='testing',
            is_online=False)
        self.area_of_interest = education_constants.AREAS_OF_INTEREST[8][0]
        self.area_of_interest2 = education_constants.AREAS_OF_INTEREST[1][0]
        self.degree_level = education_constants.DEGREE_LEVEL[0][0]
        self.degree_level2 = education_constants.DEGREE_LEVEL[1][0]

        # create pricing_tier_group and pricing_tier
        self.pricing_tier_group = PricingTierGroup.objects.create(
            name='Pricing Tier A')
        self.pricing_tier = PricingTier.objects.create(
            pricing_tier_group=self.pricing_tier_group, lower_bound=5.50,
            upper_bound=15.25, payout=8.00)

        # create product and offer
        self.product1 = EducationProduct.objects.create(
            name='Associate of Arts in Accounting',
            short_description='testing', description='testing',
            product_group=self.product_group1, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest)
        self.product2 = EducationProduct.objects.create(
            name='Associate in Accounting',
            short_description='testing', description='testing',
            product_group=self.product_group1, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest)
        self.product3 = EducationProduct.objects.create(
            name='That one accouting degree',
            short_description='testing', description='testing',
            product_group=self.product_group2, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest)
        self.product4 = EducationProduct.objects.create(
            name='Another Accounting Degree??',
            short_description='testing', description='testing',
            product_group=self.product_group2, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest)
        self.product5 = EducationProduct.objects.create(
            name='We\'re all just accountants I guess',
            short_description='testing', description='testing',
            product_group=self.product_group3, degree_level=self.degree_level,
            area_of_interest=self.area_of_interest)
        self.offer_contract1 = OfferContract.objects.create(
            client=self.client,
            name=self.product1.name,
            parent=self.buyer_contract,
            offer_data={'product_id': self.product1.pk})
        self.offer_contract1.tags.add(self.tag2)
        self.offer_contract2 = OfferContract.objects.create(
            client=self.client,
            name=self.product2.name,
            parent=self.buyer_contract,
            offer_data={'product_id': self.product2.pk})
        self.offer_contract3 = OfferContract.objects.create(
            client=self.client,
            name=self.product3.name,
            parent=self.buyer_contract,
            offer_data={'product_id': self.product3.pk})
        self.offer_contract4 = OfferContract.objects.create(
            client=self.client,
            name=self.product4.name,
            parent=self.buyer_contract,
            offer_data={'product_id': self.product4.pk})
        self.offer_contract5 = OfferContract.objects.create(
            client=self.client,
            name=self.product5.name,
            parent=self.buyer_contract,
            offer_data={'product_id': self.product5.pk})
        self.offer1 = Offer.objects.get(contract=self.offer_contract1)
        self.offer2 = Offer.objects.get(contract=self.offer_contract2)
        self.offer3 = Offer.objects.get(contract=self.offer_contract3)
        self.offer4 = Offer.objects.get(contract=self.offer_contract4)
        self.offer5 = Offer.objects.get(contract=self.offer_contract5)

        base_bio = BaseTextField.objects.create(
            name='bio', label='Bio',
            description='Tell us about yourself',
            type=form_constants.FIELD_TYPE_TEXT)
        self.bio_text_field = TextField.clone_base_field(
            base_field=base_bio, form=self.offer_contract1.form, order=0)
        base_pets = BaseTextField.objects.create(
            name='pets', label='Pets',
            description='What are your pet\'s names?',
            type=form_constants.FIELD_TYPE_TEXT)
        self.pets_text_field = TextField.clone_base_field(
            base_field=base_pets, form=self.offer_contract2.form, order=1)
        base_coffee = BaseTextField.objects.create(
            name='coffee', label='Coffee',
            description='What is your favorite type of coffee',
            type=form_constants.FIELD_TYPE_TEXT)
        self.coffee_text_field = TextField.clone_base_field(
            base_field=base_coffee, order=2,
            form=self.offer_contract4.form)

        # create User
        self.user = User.objects.create_user(
            email='test_admin@gmail.com', first_name='admin', last_name='test',
            password='test', is_admin=True)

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
            'degree_level': self.degree_level,
            'ip_address': '127.0.0.1',
            'leadidtoken': 'EJDKFNDA-AJKSDFNE'
        }
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_internal_search_formatting(self):
        """ Test that SearchAPISerializer is formatting offers properly """
        response = self.c.get('/api/search/', self.search_data)
        actual = response.json()
        expected = {
            'id': actual.get('id'),
            'offers': [
                {'id': self.brand1.pk,
                 'name': self.brand1.name,
                 'short_description': self.brand1.short_description,
                 'logos': list(self.brand1.logos.all()),
                 'banners': list(self.brand1.banners.all()),
                 'alias': self.brand1.alias,
                 'website': self.brand1.website,
                 'product_groups': [
                     {'id': self.product_group1.pk,
                      'name': self.product_group1.name,
                      'short_description': self.product_group1.short_description,
                      'logos': [],
                      'banners': [],
                      'is_online': self.product_group1.is_online,
                      'address1': self.product_group1.address1,
                      'address2': self.product_group1.address2,
                      'city': self.product_group1.city,
                      'state': self.product_group1.state,
                      'postal_code': self.product_group1.postal_code,
                      'phone_type': self.product_group1.phone_type,
                      'phone_number': self.product_group1.phone_number,
                      'phone_extension': self.product_group1.phone_extension,
                      'description': self.product_group1.description,
                      'products': [
                          {'id': self.product1.pk,
                           'name': self.product1.name,
                           'short_description': self.product1.short_description,
                           'area_of_interest': self.product1.area_of_interest,
                           'degree_level': self.product1.degree_level,
                           'description': self.product1.description,
                           'product_group': self.product1.product_group.pk,
                           'offer_id': self.offer1.pk,
                           'offer_hash': self.create_hash(self.offer1)},
                          {'id': self.product2.pk,
                           'name': self.product2.name,
                           'short_description': self.product2.short_description,
                           'area_of_interest': self.product2.area_of_interest,
                           'degree_level': self.product2.degree_level,
                           'description': self.product2.description,
                           'product_group': self.product2.product_group.pk,
                           'offer_id': self.offer2.pk,
                           'offer_hash': self.create_hash(self.offer2)}
                      ]},
                     {'id': self.product_group2.pk,
                      'name': self.product_group2.name,
                      'short_description': self.product_group2.short_description,
                      'logos': [],
                      'banners': [],
                      'is_online': self.product_group2.is_online,
                      'address1': self.product_group2.address1,
                      'address2': self.product_group2.address2,
                      'city': self.product_group2.city,
                      'state': self.product_group2.state,
                      'postal_code': self.product_group2.postal_code,
                      'phone_type': self.product_group2.phone_type,
                      'phone_number': self.product_group2.phone_number,
                      'phone_extension': self.product_group2.phone_extension,
                      'description': self.product_group2.description,
                      'products': [
                          {'id': self.product3.pk,
                           'name': self.product3.name,
                           'short_description': self.product3.short_description,
                           'area_of_interest': self.product3.area_of_interest,
                           'degree_level': self.product3.degree_level,
                           'description': self.product3.description,
                           'product_group': self.product3.product_group.pk,
                           'offer_id': self.offer3.pk,
                           'offer_hash': self.create_hash(self.offer3)},
                          {'id': self.product4.pk,
                           'name': self.product4.name,
                           'short_description': self.product4.short_description,
                           'area_of_interest': self.product4.area_of_interest,
                           'degree_level': self.product4.degree_level,
                           'description': self.product4.description,
                           'product_group': self.product4.product_group.pk,
                           'offer_id': self.offer4.pk,
                           'offer_hash': self.create_hash(self.offer4)}
                      ]}
                 ], 'custom_questions': [
                    {
                        'id': self.bio_text_field.pk,
                        'contract': self.bio_text_field.contract,
                        'type': self.bio_text_field.type,
                        'mapping': self.bio_text_field.mapping,
                        'label': self.bio_text_field.label,
                        'order': self.bio_text_field.order,
                        'deliver': self.bio_text_field.deliver,
                        'required': self.bio_text_field.required,
                        'form': self.bio_text_field.form_id,
                        'base_field': self.bio_text_field.base_field_id
                    },
                    {
                        'id': self.pets_text_field.pk,
                        'contract': self.pets_text_field.contract,
                        'type': self.pets_text_field.type,
                        'mapping': self.pets_text_field.mapping,
                        'label': self.pets_text_field.label,
                        'order': self.pets_text_field.order,
                        'deliver': self.pets_text_field.deliver,
                        'required': self.pets_text_field.required,
                        'form': self.pets_text_field.form_id,
                        'base_field': self.pets_text_field.base_field_id
                    },
                    {
                        'id': self.coffee_text_field.pk,
                        'contract': self.coffee_text_field.contract,
                        'type': self.coffee_text_field.type,
                        'mapping': self.coffee_text_field.mapping,
                        'label': self.coffee_text_field.label,
                        'order': self.coffee_text_field.order,
                        'deliver': self.coffee_text_field.deliver,
                        'required': self.coffee_text_field.required,
                        'form': self.coffee_text_field.form_id,
                        'base_field': self.coffee_text_field.base_field_id
                    }],
                 'tags': [self.tag1.name, self.tag2.name]},
                {'id': self.brand2.pk,
                 'name': self.brand2.name,
                 'short_description': self.brand2.short_description,
                 'logos': [],
                 'banners': [],
                 'alias': self.brand2.alias,
                 'website': self.brand2.website,
                 'product_groups': [
                     {'id': self.product_group3.pk,
                      'name': self.product_group3.name,
                      'short_description': self.product_group3.short_description,
                      'logos': [],
                      'banners': [],
                      'is_online': self.product_group3.is_online,
                      'address1': self.product_group3.address1,
                      'address2': self.product_group3.address2,
                      'city': self.product_group3.city,
                      'state': self.product_group3.state,
                      'postal_code': self.product_group3.postal_code,
                      'phone_type': self.product_group3.phone_type,
                      'phone_number': self.product_group3.phone_number,
                      'phone_extension': self.product_group3.phone_extension,
                      'description': self.product_group3.description,
                      'products': [
                          {'id': self.product5.pk,
                           'name': self.product5.name,
                           'short_description': self.product5.short_description,
                           'area_of_interest': self.product5.area_of_interest,
                           'degree_level': self.product5.degree_level,
                           'description': self.product5.description,
                           'product_group': self.product5.product_group.pk,
                           'offer_id': self.offer5.pk,
                           'offer_hash': self.create_hash(self.offer5)},
                      ]}
                 ],
                 'custom_questions': [],
                 'tags': [self.tag1.name]
                 }
            ]
        }
        self.assertEqual(actual, expected)

    def create_hash(self, offer):
        pre_hash = '{}{}'.format(offer.product.pk, offer.pk)
        return hash_obj(pre_hash)

    def test_full_implementation(self):
        full_implementation_response = self.c.get('/api/search/', self.search_data)
        offers = {'id': full_implementation_response.json().get('id'),
                  'offers': [self.offer1, self.offer2, self.offer3, self.offer4, self.offer5]}

        expected = SearchAPISerializer(offers).data
        self.assertEqual(
            full_implementation_response.json(), expected)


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
        # self.buyer_contract.caps = []

        # create buyer delivery (revenue_method)
        self.buyer_base_delivery = BaseDelivery.objects.create(
            type='HttpPostDelivery',
            target='http://staging-web1.aws.nihosts.net:3000/api/v1/lead/submit/',
        )
        self.buyer_delivery = BuyerDelivery.objects.create(
            response_parser='Proton',
            base_delivery=self.buyer_base_delivery,
            buyer_contract=self.buyer_contract)
        self.buyer_contract.revenue_method = self.buyer_delivery
        self.buyer_contract.save()

        # create partner_contract w/ campaign. create brand, product_group and
        # aoi/degree_level
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads of Utah',
            channel=self.channel, vertical=self.vertical)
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
        self.area_of_interest = education_constants.AREAS_OF_INTEREST[0]
        self.area_of_interest2 = education_constants.AREAS_OF_INTEREST[1]
        self.degree_level = education_constants.DEGREE_LEVEL[0]
        self.degree_level2 = education_constants.DEGREE_LEVEL[1]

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
        self.offer_contract1 = OfferContract.objects.create(
            client=self.client,
            name='Associate of Arts in Accounting',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract1.name)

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

        # create User
        self.user = User.objects.create_user(
            email='test_admin@gmail.com', first_name='admin', last_name='test',
            password='test', is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_complete_offer_content_api(self):
        offer = Offer.objects.last()
        complete_offer_content_response = self.c.get(
            '/api/search/complete-offer/',
            data={'offer_id': offer.pk, 'campaign_code': self.campaign.code})

        expected = CompleteOfferContentSerializer(self.offer).data
        self.assertEqual(
            complete_offer_content_response.json(), expected)
        # Test that default fields are there (offer_contract, email, campaign')
        mappings = [field['mapping'] for field in complete_offer_content_response.json()['offer_form']['fields']]
        required_fields = ['email', 'offer_contract', 'campaign']
        self.assertTrue(all(required_field in mappings for required_field in required_fields))
