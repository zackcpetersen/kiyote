from django.test import Client, TestCase, TransactionTestCase

from organizations.models import Organization
from clients.models import Client as ClientModel


class AccountsCreationtest(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.organization = Organization.objects.create(name='Neutron', slug='neutron')
        self.client = ClientModel.objects.create(organization=self.organization, name='Powerlifting Gyms',
                                                 slug='powerlifting-gym')

    def test_user_creation(self):
        self.c = Client()
        self.creation_response = self.c.post('/api/users/',
                                             content_type='application/json',
                                             data={
                                                'first_name': 'test',
                                                'last_name': 'last test',
                                                'email': 'test@gmail.com',
                                                'organization': self.organization.pk,
                                                'is_staff': True,
                                                'password': 'changeme123'})
        
        self.assertEqual(self.creation_response.json(), {
            'first_name': 'test',
            'last_name': 'last test',
            'email': 'test@gmail.com',
            'organization': 1,
            'is_staff': True,
        })
