from datetime import datetime, date

import pytz
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient

from accounts.models import User


class CapsTests(TenantTestCase):
    def setUp(self):
        # Create User
        self.user = User.objects.create_user(email='test_admin@gmail.com',
                                             first_name='admin',
                                             last_name='test',
                                             password='test')

        # Login
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.user)

        # Misc
        self.month_date = datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=pytz.UTC)
        self.day_date = datetime(2020, 3, 31, 20, 26, 0, 0, tzinfo=pytz.UTC)
        self.caps_url = '/api/caps/'
        self.day_cap_url = '/api/day-cap/'
        self.month_cap_url = '/api/month-cap/'

    def test_cap_creation(self):
        # Test that no caps exist yet
        caps_get_response = self.c.get(self.caps_url)
        self.assertFalse(caps_get_response.json())

        # Create parent cap
        caps_post_response = self.c.post(self.caps_url)
        self.assertEqual(caps_post_response.json()['pk'], 1)

        # Create Month and Day caps
        month_cap_data = {
            'date': date.today().replace(day=1),
            'limit': 420,
            'parent': 1
        }
        month_cap_post_response = self.c.post(
            self.month_cap_url,
            content_type='application/json',
            data=month_cap_data
        )
        # Test month cap limits match
        self.assertEqual(month_cap_post_response.json()['limit'], 420)

        day_cap_data = {
            'date': date.today(),
            'limit': 69,
            'parent': 1
        }
        day_cap_post_response = self.c.post(
            self.day_cap_url,
            content_type='application/json',
            data=day_cap_data
        )
        # Test that day cap limits match
        self.assertEqual(day_cap_post_response.json()['limit'], 69)

