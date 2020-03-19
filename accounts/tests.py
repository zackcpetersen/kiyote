from django.test import Client, TestCase, TransactionTestCase

from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from organizations.models import Organization
from clients.models import Client as ClientModel


class AccountsCreationtest(TenantTestCase):

    def setUp(self):
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')

    def test_user_creation(self):
        self.c = TenantClient(self.tenant)
        self.creation_response = self.c.post('/api/users/',
                                             content_type='application/json',
                                             data={
                                                'first_name': 'test',
                                                'last_name': 'last test',
                                                'email': 'test@gmail.com',
                                                'is_staff': True,
                                                'password': 'changeme123'})
        
        self.assertEqual(self.creation_response.json(), {
            'first_name': 'test',
            'last_name': 'last test',
            'email': 'test@gmail.com',
            'is_staff': True,
        })
