import os
import shutil

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from django.test import override_settings

from accounts.api.serializers import UserSerializer
from accounts.models import User
from clients.models import Client


class AccountsTests(TenantTestCase):
    def setUp(self):
        self.client = Client.objects.create(name='Powerlifting Gyms',
                                            slug='powerlifting-gym')
        self.org_user = User.objects.create_user(email='org-email@gmail.com',
                                                 first_name='test',
                                                 last_name='test',
                                                 password='test',
                                                 is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.force_login(self.org_user)

        self.current_user_url = '/api/current-user/'
        self.user_create_update_url = '/api/users/'
        self.reset_pass_url = '/api/reset-password/'
        self.user_avatar_url = '/api/user-avatars/'

    def test_current_user_endpoint(self):
        get_resp = self.c.get(self.current_user_url)
        serializer = UserSerializer(self.org_user)

        self.assertEqual(get_resp.json(), serializer.data)

    def test_user_creation_endpoint(self):
        data = {'email': 'testing@gmail.com',
                'first_name': 'Testing',
                'last_name': 'testerson',
                'password': 'admin',
                'is_admin': True}
        creation_resp = self.c.post(self.user_create_update_url, data)
        user = User.objects.get(email=data['email'])
        self.assertEqual(creation_resp.json()['email'], user.email)
        creds = {'username': data['email'], 'password': data['password']}
        self.assertTrue(self.c.login(**creds))

    def test_user_update_endpoint(self):
        data = {'email': 'testing@gmail.com',
                'first_name': 'Testing',
                'last_name': 'testerson',
                'password': 'admin',
                'is_admin': True}
        user = User.objects.create_user(**data)
        updated = {'email': 'testing@gmail.com',
                   'first_name': 'mickleback',
                   'last_name': 'testerson',
                   'is_admin': True}
        update_url = '{}{}/'.format(self.user_create_update_url, user.pk)
        upd_resp = self.c.put(update_url, updated, content_type='application/json')
        user = User.objects.get(pk=upd_resp.json()['id'])
        self.assertEqual(user.first_name, updated['first_name'])

        # Test that password change from here DOES NOT work
        data.update({'password': 'shouldntworkatall'})
        should_fail_resp = self.c.put(update_url, data, content_type='application/json')
        api_error = {'detail': 'Please only reset password through specific password '
                               'reset endpoint - /api/reset-password/'}
        self.assertEqual(should_fail_resp.json(), api_error)

    def test_reset_password_endpoint(self):
        data = {'new_password': 'suhsuhdude', 'confirm_password': 'suhsuhdude'}
        self.c.force_login(self.org_user)
        resp = self.c.post(self.reset_pass_url, data)
        exp_resp = {'password': 'Password Successfully Changed'}
        self.assertEqual(resp.json(), exp_resp)

    def test_non_admin_user_access(self):
        data = {'email': 'testing@gmail.com',
                'first_name': 'Testing',
                'last_name': 'testerson',
                'password': 'admin',
                'client': self.client}
        user = User.objects.create_user(**data)
        self.c.force_login(user)
        non_permitted_urls = [
            '/api/users/',
            '/api/buyers/',
            '/api/clients/',
            '/api/lead/',
            '/api/partners/',
            '/api/forms/'
        ]
        for url in non_permitted_urls:
            data = {}
            request = self.c.post(url, data)
            self.assertEqual(request.status_code, 403)

    @override_settings(MEDIA_ROOT=os.path.join(settings.PROJECT_ROOT,
                                               "media/test"))
    @override_settings(MEDIA_URL='/media/test/')
    def test_user_avatar_upload(self):
        filepath = os.path.join(settings.PROJECT_ROOT,
                                'products/test_image.jpg')
        image_file = open(filepath, 'rb')
        uploaded_image = SimpleUploadedFile(image_file.name, image_file.read())
        imagefield_content = {
            'image': uploaded_image,
            'height': 600,
            'width': 600,
            'total_size': 90000,
            'alt': 'test-image',
            'user': self.org_user.id,
            'scale_name': 'original',
            'file_name': 'test_image'
        }
        user_avatar_upload_response = self.c.post(self.user_avatar_url,
                                                  imagefield_content)
        # Was Image uploaded successfully and does User have Image object
        self.assertEqual(user_avatar_upload_response.status_code, 201)
        self.assertEqual(user_avatar_upload_response.json().get('id'), self.org_user.user_avatar.id)


def tearDownModule():
    try:
        shutil.rmtree(os.path.join(settings.PROJECT_ROOT, "media/test"))
    except OSError:
        pass
