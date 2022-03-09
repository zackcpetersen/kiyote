import os
import shutil

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient
from django.test import override_settings

from accounts.api.serializers import UserSerializer
from accounts.constants import UPDATE, DELETE, CREATE
from accounts.models import User, UserChangeLog
from clients.models import Client


class AccountsTests(FastTenantTestCase):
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
        self.forgot_pass_url = '/api/forgot-password/'
        self.user_avatar_url = '/api/user-avatars/'

        # Urls for Change Log Testing
        self.buyer_group_url = '/api/buyer-groups/'
        self.change_log_url = '/api/user-change-log/'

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

        incorrect_data = {'email': 'n3rdn1nja@gmail.com',
                          'first_name': 'Zach',
                          'last_name': 'Peterson',
                          'password': 'ninjaswagbruh',
                          'is_admin': False}
        incorrect_response = self.c.post(self.user_create_update_url, incorrect_data)
        self.assertEqual(incorrect_response.json(), {'detail': 'Client is required for non-admin users'})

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
        incorrect_data = {'new_password': 'n3rdn1nja123', 'confirm_password': 'n3rdn1nja321'}
        incorrect_request = self.c.post(self.reset_pass_url, incorrect_data)
        self.assertEqual(incorrect_request.json(), {'confirm_password': ['Both passwords must match!']})
        data = {'new_password': 'suhsuhdude', 'confirm_password': 'suhsuhdude'}
        resp = self.c.post(self.reset_pass_url, data)
        exp_resp = {'password': 'Password Successfully Changed'}
        self.assertEqual(resp.json(), exp_resp)

    def test_forgot_password_endpoint(self):
        data = {'email': 'n3rdn1nja@gmail.com'}
        response = self.c.post(self.forgot_pass_url, data)
        self.assertEqual(response.json(), {'email': ['{} is not associated to an account!'.format(data['email'])]})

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
                                'accounts/test_600_by_600.jpg')
        image_file = open(filepath, 'rb')
        uploaded_image = SimpleUploadedFile(image_file.name, image_file.read())
        imagefield_content = {
            'image': uploaded_image,
            'height': 600,
            'width': 600,
            'total_size': 90000,
            'alt': 'test_600_by_600',
            'user': self.org_user.id,
            'scale_name': 'original',
            'file_name': 'test_image'
        }
        user_avatar_upload_response = self.c.post(self.user_avatar_url,
                                                  imagefield_content)
        # Was Image uploaded successfully and does User have Image object
        self.assertEqual(user_avatar_upload_response.status_code, 201)
        self.assertEqual(user_avatar_upload_response.json().get('id'), self.org_user.user_avatar.id)

        # Test that some non can't upload avatar to that user
        non_admin_user = User.objects.create_user(email='nerdninja@gmail.com',
                                                  first_name='Not',
                                                  last_name='Admin',
                                                  password='not-admin',
                                                  is_admin=False,
                                                  client=self.client
                                                  )
        self.c.force_login(non_admin_user)
        non_upload_response = self.c.patch('{}{}/'.format(self.user_avatar_url, self.org_user.user_avatar.id),
                                           imagefield_content)
        self.assertEqual(non_upload_response.status_code, 403)

        # Now test on the correct user to make sure permission works correctly
        self.c.force_login(self.org_user)
        patch_data = {
            'alt': 'new name'
        }
        correct_permission_response = self.c.patch('{}{}/'.format(self.user_avatar_url, self.org_user.user_avatar.id),
                                                   patch_data, content_type="application/json")
        self.assertEqual(correct_permission_response.json()['alt'], patch_data['alt'])

    def test_user_change_log(self):
        # Should Create a Create Log
        self.c.post(self.buyer_group_url, {"name": "suhsuhsuh nerdninja extra swag"})
        change_log_response = self.c.get(self.change_log_url).json()
        first_log = UserChangeLog.objects.first()
        expected_change_log = [
            {
                'id': first_log.id,
                'created_at': change_log_response[0]['created_at'],
                'action': CREATE,
                'model_name': first_log.model_name,
                'instance_id': first_log.instance_id,
                'old_data': first_log.old_data,
                'new_data': first_log.new_data,
                'user': self.org_user.id
            }
        ]
        self.assertEqual(expected_change_log, change_log_response)

        # Should create an Update Log
        patch_data = {"name": "changing name"}
        self.c.patch('{}{}/'.format(self.buyer_group_url, first_log.id),
                                      content_type='application/json', data=patch_data)
        update_change_log = self.c.get(self.change_log_url, {
            "instance_id": first_log.instance_id,
            "model_name": "BuyerGroup",
            "user": self.org_user.id,
            "action": UPDATE
        }).json()
        second_log = UserChangeLog.objects.get(id=update_change_log[0]['id'])
        expected_update_log = [
            {
                'id': update_change_log[0]['id'],
                'created_at': update_change_log[0]['created_at'],
                'action': UPDATE,
                'model_name': 'BuyerGroup',
                'instance_id': first_log.instance_id,
                'old_data': second_log.old_data,
                'new_data': second_log.new_data,
                'user': self.org_user.id
            }
        ]
        self.assertEqual(expected_update_log, update_change_log)

        # Should create a Delete Log
        self.c.delete('{}{}/'.format(self.buyer_group_url, first_log.id))
        deleted_change = UserChangeLog.objects.last()
        delete_change_log = self.c.get(self.change_log_url, {"action": DELETE}).json()
        expected_delete_log = [
            {
                'id': deleted_change.id,
                'created_at': delete_change_log[0]['created_at'],
                'action': DELETE,
                'model_name': 'BuyerGroup',
                'instance_id': first_log.instance_id,
                'old_data': delete_change_log[0]['old_data'],
                'new_data': None,
                'user': self.org_user.id
            }
        ]
        self.assertEqual(expected_delete_log, delete_change_log)




def tearDownModule():
    try:
        shutil.rmtree(os.path.join(settings.PROJECT_ROOT, "media/test"))
    except OSError:
        pass
