import json

from datetime import datetime
from django.core.files.uploadedfile import SimpleUploadedFile
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from freezegun import freeze_time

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
    def test_create_brand_logo(self):
        pass

    @freeze_time("2020-04-22 12:00:01")
    def test_create_brand_banner(self):
        pass


class CampusApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

    @freeze_time("2020-04-22 12:00:01")
    def test_create_campus(self):
        b1 = Brand.objects.create(name='Test Brand',
                                  short_description='testing',
                                  created_at=datetime.now(),
                                  updated_at=datetime.now(),
                                  alias='TC', vertical='education')

        campus_data = {
            'name': 'Test Campus',
            'short_description': 'This is a test of the campus creation',
            'brand': b1.pk,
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
    def test_create_campus_logo(self):
        pass

    @freeze_time("2020-04-22 12:00:01")
    def test_create_campus_banner(self):
        pass


class ProductApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test')
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

    @freeze_time("2020-04-22 12:00:01")
    def test_create_product(self):
        b1 = Brand.objects.create(name='Test Brand',
                                  short_description='testing',
                                  created_at=datetime.now(),
                                  updated_at=datetime.now(),
                                  alias='TC', vertical='solar')

        product_data = {
            'name': 'Test Product',
            'short_description': 'This is a test of the product creation',
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'brand': b1.pk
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

    @freeze_time("2020-04-22 12:00:01")
    def test_create_education_product(self):
        b1 = Brand.objects.create(name='Test Brand',
                                  short_description='testing',
                                  created_at=datetime.now(),
                                  updated_at=datetime.now(),
                                  alias='TC', vertical='education')
        c1 = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), brand=b1,
            address='123 test ln, slc, ut 84101', phone_type='work',
            phone_number='8015551234', phone_extension='1234',
            description='longer testing')

        education_product_data = {
            'name': 'Test Education Product',
            'short_description': 'Testing education product creation',
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'brand': b1.pk,
            'campus': c1.pk,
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
