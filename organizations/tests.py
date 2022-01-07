from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from rest_framework.status import HTTP_503_SERVICE_UNAVAILABLE, HTTP_400_BAD_REQUEST

from accounts.models import User
from clients.models import Client


class OrganizationsTests(TenantTestCase):
    def setUp(self):
        self.client = Client.objects.create(name='nerdn1njacon',
                                            slug='nerdn1nja83')
        self.org_user = User.objects.create_user(email='org-email@gmail.com',
                                                 first_name='test',
                                                 last_name='test',
                                                 password='test',
                                                 is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.org_user)

        self.organization_url = '/api/organizations/'
        self.search_url = '/api/search/'
        self.submit_url = '/api/submit/'
        self.direct_submit_url = '/api/direct-submit/'
        self.typeform_submit = '/api/search/typeform/'

    def test_organization_pause(self):
        pre_pause_search_response = self.c.get(self.search_url, {})
        self.assertEqual(pre_pause_search_response.status_code, HTTP_400_BAD_REQUEST)

        # Turn Organization to Paused
        self.c.patch(self.organization_url + '1/', data={'paused': True}, content_type="application/json")

        search_response = self.c.get(self.search_url, {})
        self.assertEqual(search_response.status_code, HTTP_503_SERVICE_UNAVAILABLE)
        submit_response = self.c.post(self.submit_url, {})
        self.assertEqual(submit_response.status_code, HTTP_503_SERVICE_UNAVAILABLE)
        direct_submit_response = self.c.post(self.direct_submit_url, {})
        self.assertEqual(direct_submit_response.status_code, HTTP_503_SERVICE_UNAVAILABLE)
        typeform_submit_response = self.c.post(self.typeform_submit, {})
        self.assertEqual(typeform_submit_response.status_code, HTTP_503_SERVICE_UNAVAILABLE)

        self.c.patch(self.organization_url + '1/', data={'paused': False}, content_type="application/json")

        post_pause_search_response = self.c.get(self.search_url, {})
        self.assertEqual(post_pause_search_response.status_code, HTTP_400_BAD_REQUEST)
