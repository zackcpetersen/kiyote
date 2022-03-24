from django.core.cache import cache
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient
from rest_framework import status
from unittest.mock import patch

from accounts.models import User


class NeutronTests(FastTenantTestCase):
    def setUp(self):
        self.maxDiff = None
        self.login_url = '/api/accounts/login/'
        self.current_user_url = '/api/current-user/'
        self.c = TenantClient(self.tenant)
        self.org_user = User.objects.create_user(email='org-email@gmail.com',
                                                 first_name='test',
                                                 last_name='test',
                                                 password='test',
                                                 is_admin=True)
        cache.clear()

    @patch('rest_framework.throttling.AnonRateThrottle.get_rate')
    def test_anon_throttling(self, mock):
        mock.return_value = '1/day'
        response = self.c.get(self.login_url, {})
        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,  # some fields are required
        )
        response = self.c.get(self.login_url, {})
        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )

    @patch('rest_framework.throttling.UserRateThrottle.get_rate')
    def test_authenticated_throttling(self, mock):
        mock.return_value = '10/day'
        self.c.force_login(self.org_user)

        for i in range(10):
            self.c.get(self.current_user_url)

        response = self.c.get(self.current_user_url)
        self.assertEqual(
            response.status_code,
            status.HTTP_429_TOO_MANY_REQUESTS,
        )
