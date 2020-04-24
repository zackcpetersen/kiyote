import json
import shutil

from datetime import datetime
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from freezegun import freeze_time

from products import constants
from accounts.models import User
from products.models.core_models import *
from products.models.education_models import *


class BrandApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

    @freeze_time("2020-04-22 12:00:01")
    def test_create_brand(self):
        brand_data = {
            'name': 'Test Brand',
            'short_description': 'This is a test of the brand creation',
            'alias': 'TB',
            'vertical': 'solar',
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        brand_create_response = self.c.post('/api/brands/', brand_data)

        self.assertEqual(
            json.loads(json.dumps(brand_create_response.json())),
            {
                "id": 1,
                "name": "Test Brand",
                "short_description": "This is a test of the brand creation",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "alias": "TB",
                "vertical": "solar"
            }
        )

    @freeze_time("2020-04-22 12:00:01")
    @override_settings(MEDIA_ROOT=os.path.join(settings.PROJECT_ROOT, "media/test"))
    @override_settings(MEDIA_URL='/media/test/')
    def test_create_brand_images(self):
        brand = Brand.objects.create(name='Test Brand',
                                     short_description='testing',
                                     created_at=datetime.now(),
                                     updated_at=datetime.now(),
                                     alias='TC', vertical='education')

        filepath = os.path.join(settings.PROJECT_ROOT,
                                'products/test_image.jpg')
        image_file = open(filepath, 'rb')
        uploaded_image = SimpleUploadedFile(image_file.name, image_file.read())
        imagefield_content = {
            'image': uploaded_image,
            'height': 300,
            'width': 300,
            'total_size': 90000,
            'alt': 'test-image',
            'brand': brand.pk,
            'scale_name': 'original',
            'file_name': 'test_image'
        }
        add_brand_logo_response = self.c.post('/api/brand-logos/',
                                              imagefield_content)

        self.assertEqual(
            json.loads(json.dumps(add_brand_logo_response.json())),
            {'id': 1, 'created_at': '2020-04-22T12:00:01Z',
             'updated_at': '2020-04-22T12:00:01Z',
             'image': 'http://tenant.test.com/media/test/products_brandlogo/test_image.jpg',
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'brand': 1}
        )


class CampusApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.brand = Brand.objects.create(name='Test Brand',
                                          short_description='testing',
                                          created_at=datetime.now(),
                                          updated_at=datetime.now(),
                                          alias='TC', vertical='education')

    @freeze_time("2020-04-22 12:00:01")
    def test_create_campus(self):
        campus_data = {
            'name': 'Test Campus',
            'short_description': 'This is a test of the campus creation',
            'brand': self.brand.pk,
            'address': '123 test ln, SLC, UT 84101',
            'phone_type': 'work',
            'phone_number': '8015551234',
            'phone_extension': '473',
            'description': 'Longer description of campus',
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        campus_create_response = self.c.post('/api/campuses/', campus_data)

        self.assertEqual(
            json.loads(json.dumps(campus_create_response.json())),
            {
                "id": 1,
                "name": "Test Campus",
                "short_description": "This is a test of the campus creation",
                "brand": 1,
                "address": "123 test ln, SLC, UT 84101",
                "phone_type": "work",
                "phone_number": "8015551234",
                "phone_extension": "473",
                "description": "Longer description of campus",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
            }
        )

    @freeze_time("2020-04-22 12:00:01")
    @override_settings(MEDIA_ROOT=os.path.join(settings.PROJECT_ROOT, "media/test"))
    @override_settings(MEDIA_URL='/media/test/')
    def test_create_campus_images(self):
        c1 = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=self.brand, address='123 test ln, slc, ut 84101',
            phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='longer testing')

        filepath = os.path.join(settings.PROJECT_ROOT,
                                'products/test_image.jpg')
        image_file = open(filepath, 'rb')
        uploaded_image = SimpleUploadedFile(image_file.name, image_file.read())
        imagefield_content = {
            'image': uploaded_image,
            'height': 300,
            'width': 300,
            'total_size': 90000,
            'alt': 'test-image',
            'campus': c1.pk,
            'scale_name': 'original',
            'file_name': 'test_image'
        }
        add_campus_logo_response = self.c.post('/api/campus-logos/',
                                               imagefield_content)

        self.assertEqual(
            json.loads(json.dumps(add_campus_logo_response.json())),
            {'id': 1, 'created_at': '2020-04-22T12:00:01Z',
             'updated_at': '2020-04-22T12:00:01Z',
             'image': 'http://tenant.test.com/media/test/products_campuslogo/test_image.jpg',
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'campus': 1}
        )


class ProductApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            alias='TC', vertical='solar')

    @freeze_time("2020-04-22 12:00:01")
    def test_create_product(self):
        product_data = {
            'name': 'Test Product',
            'short_description': 'This is a test of the product creation',
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'brand': self.brand.pk
        }

        product_create_response = self.c.post('/api/products/', product_data)

        self.assertEqual(
            json.loads(json.dumps(product_create_response.json())),
            {
                "id": 1,
                "name": "Test Product",
                "short_description": "This is a test of the product creation",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "brand": 1
            }
        )


class EducationProductApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            alias='TC', vertical='education')
        self.campus = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=self.brand, address='123 test ln, slc, ut 84101',
            phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='longer testing description')

    @freeze_time("2020-04-22 12:00:01")
    def test_create_education_product(self):
        education_product_data = {
            'name': 'Test Education Product',
            'short_description': 'Testing education product creation',
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'brand': self.brand.pk,
            'campus': self.campus.pk,
            'description': 'longer description for the education product'
        }

        education_product_create_response = self.c.post(
            '/api/education-products/', education_product_data)

        self.assertEqual(
            json.loads(json.dumps(education_product_create_response.json())),
            {
                "brand": 1,
                "campus": 1,
                "id": 1,
                "name": "Test Education Product",
                "short_description": "Testing education product creation",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "description": "longer description for the education product"
            }
        )


def tearDownModule():
    print("Deleting temporary files...")
    try:
        shutil.rmtree(os.path.join(settings.PROJECT_ROOT, "media/test"))
    except OSError as e:
        print(e)
        pass
