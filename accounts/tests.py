from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User
from clients.models import Client as ClientModel


class AccountsTests(TenantTestCase):
    def setUp(self):
        self.client = ClientModel.objects.create(name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')
        self.org_user = User.objects.create_user(email='org-email@gmail.com',
                                                 first_name='test',
                                                 last_name='test',
                                                 password='test')

    def test_user_creation(self):
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.org_user)
        self.creation_response = self.c.post('/api/users/',
                                             content_type='application/json',
                                             data={
                                                'first_name': 'test',
                                                'last_name': 'last test',
                                                'email': 'test1@gmail.com',
                                                'is_staff': True,
                                                'password': 'changeme123'})
        
        self.assertEqual(self.creation_response.json(), {
            'first_name': 'test',
            'last_name': 'last test',
            'email': 'test1@gmail.com',
            'id': 2
        })

    def test_user_creation_endpoint(self):
        pass
    
    def test_user_update_endpoint(self):
        pass

    def test_reset_password_endpoint(self):
        pass

    def test_forgot_password_endpoint(self):
        pass
