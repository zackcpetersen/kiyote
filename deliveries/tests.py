import json
import uuid
from datetime import datetime

import pytz
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from contracts.constants import MOCK_PREPROCESSOR_RESPONSE
from buyers.models import BuyerContract, Offer, OfferContract
from buyers.preprocessors import MockPreprocessor
from buyers.response_parsers import MockResponseParser, Proton
from contracts import constants as contract_constants
from contracts.models import Vertical
from clients.models import Client
from deliveries import constants as delivery_constants
from deliveries.models import BaseDelivery, BuyerDelivery
from deliveries.types import HttpPostDelivery, MockHttpPostDelivery
from leads import constants as leads_constants
from leads.models import DeliveryTransaction
from leads.models import Lead
from leads.stages import DeliveryStage
from neutron.test_utils import MockResponse
from partners.models import Campaign
from partners.models import PartnerContract
from products.models.core_models import Brand, Product, ProductGroup


class DeliveryTests(FastTenantTestCase):
    def setUp(self):
        # Create Clients
        self.client = Client.objects.create(name='Powerlifting Gyms Utah',
                                            slug='powerlifting-gym-utah')

        # Create BuyerContracts
        self.vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EDUCATION)
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms', vertical=self.vertical)
        self.secondary_bc = BuyerContract.objects.create(
            client=self.client, name='Crossfit Gyms', vertical=self.vertical)
        self.delivery_buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Delivery Gyms', vertical=self.vertical)

        # Create Buyer Deliveries
        self.base_delivery = BaseDelivery.objects.create(
            type='MockHttpPostDelivery',
            target='http://proton.neutroninteractive.com/api/v1/lead/submit/',
        )

        self.buyer_delivery_main = BuyerDelivery.objects.create(
            base_delivery=self.base_delivery,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract
        )

        self.buyer_delivery_secondary = BuyerDelivery.objects.create(
            base_delivery=self.base_delivery,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract
        )

        self.preprocesser_delivery = BuyerDelivery.objects.create(
            base_delivery=self.base_delivery,
            response_parser='MockResponseParser',
            buyer_contract=self.buyer_contract,
            preprocessor='MockPreprocessor'
        )


        # Add revenue method
        self.buyer_contract.revenue_method = self.buyer_delivery_main
        self.buyer_contract.save()

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads United', vertical=self.vertical)

        # Create Campaign object
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='Operation Quarantine Get-Swole',
            code='get-swole')

        # Create Product
        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')
        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, created_at=datetime.now(), updated_at=datetime.now())
        self.product = Product.objects.create(name='Quarantine Muscle Egg',
                                              short_description='testing',
                                              product_group=self.product_group)

        # Create Offers
        self.offer_contract = OfferContract.objects.create(
            client=self.client,
            name='Swole Delivery To Your Utah Door',
            parent=self.buyer_contract,
            offer_data={'product_id': self.product.id})
        self.offer = Offer.objects.get(name=self.offer_contract.name)

        # Create Lead
        self.lead = Lead.objects.create(campaign=self.campaign, offer=self.offer)
        self.lead.data = delivery_constants.lead_data
        self.lead.save()

        self.time = datetime(2020, 4, 20, 4, 20, 0, 0, tzinfo=pytz.UTC)

        self.base_delivery_endpoint = '/api/base-deliveries/'

        self.user = User.objects.create_user(
            email='my-email@gmail.com',
            first_name='test',
            last_name='test',
            password='test',
            is_admin=True)

        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

    def test_http_post_delivery(self):
        delivery_type = eval(self.buyer_delivery_main.base_delivery.type)(self.lead, self.buyer_delivery_main)
        delivery = delivery_type.deliver()

        self.assertEqual(delivery.success, True)
        self.assertEqual(delivery.response, delivery_constants.mock_response)
        self.assertEqual(delivery.request, delivery_constants.mock_request)

    def test_http_post_test_delivery(self):
        test_target = 'https://www.google.com'
        self.buyer_delivery_main.base_delivery.test_target = test_target
        self.buyer_delivery_main.save()
        delivery_type = eval(self.buyer_delivery_main.base_delivery.type)(self.lead, self.buyer_delivery_main)
        delivery = delivery_type.deliver()

        self.assertEqual(delivery.delivery.base_delivery.test_target, test_target)

    def test_preprocessor_response(self):
        delivery = eval(self.preprocesser_delivery.base_delivery.type)(self.lead.data, self.preprocesser_delivery).deliver()
        self.assertEqual(delivery.lead_data, MOCK_PREPROCESSOR_RESPONSE)

    def test_delivery_stage(self):
        submit_data = {}
        lead = Lead.objects.create(campaign=self.campaign, offer=self.offer, data={'submit_data': submit_data})
        stage = DeliveryStage()
        success, revenue_transaction = stage.process(lead.pk, str(uuid.uuid4()))

        revenue_method = None
        for transaction in lead.transaction_set.filter(type=leads_constants.TRANSACTION_DELIVERIES):
            if transaction.deliverytransaction.id == revenue_transaction.get('id'):
                revenue_method = transaction.deliverytransaction

        self.assertEqual(success, True)
        self.assertEqual(revenue_transaction.get('id'), revenue_method.id)

    def test_proton_response_parser(self):
        response_parser = eval('Proton')()
        json_data = MockResponse(request=delivery_constants.response)
        parsed_response = response_parser.parse(json_data)

        self.assertEqual(parsed_response, delivery_constants.response)
        self.assertTrue(response_parser.is_successful(parsed_response))

    def test_delivery_transaction_creation(self):
        transaction = DeliveryTransaction(
            status=leads_constants.TRANSACTION_STATUS_INITIALIZED, lead=self.lead)

        self.assertEqual(transaction.lead, self.lead)
        self.assertEqual(transaction.status,
                         leads_constants.TRANSACTION_STATUS_INITIALIZED)

        transaction.response = json.dumps(delivery_constants.response)
        transaction.completed_at = self.time
        transaction.status = leads_constants.TRANSACTION_STATUS_SUCCESS
        transaction.save()

        self.assertEqual(transaction.response, json.dumps(delivery_constants.response))
        self.assertEqual(transaction.completed_at, self.time)
        self.assertEqual(transaction.status, leads_constants.TRANSACTION_STATUS_SUCCESS)

    def test_type_target_unique_together(self):
        data = {
            'type': 'HttpPostDelivery',
            'target': 'totesfake.com',
        }

        self.c.post(self.base_delivery_endpoint, data)
        fail_resp = self.c.post(self.base_delivery_endpoint, data)

        self.assertEqual(fail_resp.json(), {'non_field_errors': ['The fields target, type must make a unique set.']})

    def test_delivery_archived_revenue_method(self):
        """
        Test that an archived delivery cannot be set as revenue method
        """
        delivery = self.buyer_contract.revenue_method
        delivery.archived = True
        delivery.save()

        self.buyer_contract.refresh_from_db()
        self.assertFalse(self.buyer_contract.revenue_method)

        # update delivery to hit signal again, should not set itself as revenue method
        delivery.buyer_contract = self.delivery_buyer_contract
        delivery.save()

        self.delivery_buyer_contract.refresh_from_db()
        self.assertFalse(self.delivery_buyer_contract.revenue_method)
        self.assertFalse(bool(self.delivery_buyer_contract.revenue_method == delivery))

        # reset delivery.buyer_contract
        delivery.buyer_contract = self.buyer_contract
        delivery.save()


class ResponseDict(dict):
    pass
