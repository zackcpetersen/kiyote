import json

from datetime import datetime
import pytz

from django_tenants.test.cases import TenantTestCase

from buyers.models import BuyerContract, Offer
from clients.models import Client
from deliveries.response_parsers import Proton
from deliveries import constants as delivery_constants
from leads import constants as leads_constants
from leads.models import DeliveryTransaction
from leads.models import Lead
from partners.models import Campaign
from partners.models import PartnerContract
from products.models import Product


class DeliveryTests(TenantTestCase):
    def setUp(self):
        # Create Clients
        self.client = Client.objects.create(name='Powerlifting Gyms Utah',
                                                 slug='powerlifting-gym-utah')

        # Create BuyerContracts
        self.buyer_contract = BuyerContract.objects.create(
            client=self.client, name='Utah Gyms')

        # Create Partner Contracts
        self.partner_contract = PartnerContract.objects.create(
            client=self.client, name='Meatheads United')

        # Create Campaign object
        self.campaign = Campaign.objects.create(
            contract=self.partner_contract,
            name='Operation Quarantine Get-Swole',
            code='get-swole')

        # Create Product
        self.product = Product.objects.create(name='Quarantine Muscle Egg')

        # Create Offers
        self.offer = Offer.objects.create(
            name='Swole Delivery To Your Utah Door',
            contract=self.buyer_contract,
            product=self.product)

        # Create Lead
        self.lead = Lead.objects.create(campaign=self.campaign, offer=self.offer)

        self.time = datetime(2020, 4, 20, 4, 20, 0, 0, tzinfo=pytz.UTC)

    def test_http_post_delivery(self):
        pass

    def test_delivery_stage(self):
        pass

    def test_proton_response_parser(self):
        response_parser = eval('Proton')()
        json_data = ResponseDict()
        json_data.content = json.dumps(delivery_constants.response)
        success, parsed_response = response_parser.parse(json_data)

        self.assertEqual(parsed_response, delivery_constants.response_data)
        self.assertEqual(success, delivery_constants.response_success)

    def test_delivery_transaction_creation(self):
        transaction = DeliveryTransaction(
            status=leads_constants.TRANSACTION_STATUS_INITIALIZED, lead=self.lead)

        self.assertEqual(transaction.lead, self.lead)
        self.assertEqual(transaction.status,
                         leads_constants.TRANSACTION_STATUS_INITIALIZED)

        transaction.response = json.dumps(delivery_constants.response_data)
        transaction.completed_at = self.time
        transaction.status = leads_constants.TRANSACTION_STATUS_SUCCESS
        transaction.save()

        self.assertEqual(transaction.response,
                         json.dumps(delivery_constants.response_data))
        self.assertEqual(transaction.completed_at, self.time)
        self.assertEqual(transaction.status, leads_constants.TRANSACTION_STATUS_SUCCESS)


class ResponseDict(dict):
    pass
