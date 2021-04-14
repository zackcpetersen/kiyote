import shutil

from datetime import datetime
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from freezegun import freeze_time

from accounts.models import User
from products.exceptions import *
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
            'website': 'www.testbrand.com',
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        brand_create_response = self.c.post('/api/brands/', brand_data)

        self.assertEqual(
            brand_create_response.json(),
            {
                "id": 1,
                "name": "Test Brand",
                "short_description": "This is a test of the brand creation",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "alias": "TB",
                "website": "www.testbrand.com",
                'clients': [],
                'offer_contracts': [],
                'products': [],
                'campuses': []
            }
        )

    @freeze_time("2020-04-22 12:00:01")
    @override_settings(MEDIA_ROOT=os.path.join(settings.PROJECT_ROOT,
                                               "media/test"))
    @override_settings(MEDIA_URL='/media/test/')
    def test_create_brand_images(self):
        brand = Brand.objects.create(name='Test Brand',
                                     short_description='testing',
                                     created_at=datetime.now(),
                                     updated_at=datetime.now(), alias='TC')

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
            add_brand_logo_response.json(),
            {'id': 1, 'created_at': '2020-04-22T12:00:01Z',
             'updated_at': '2020-04-22T12:00:01Z',
             'image': 'http://tenant.test.com/media/test/products_brandlogo/test_image.jpg',
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'brand': 2}
        )

        get_brand_logo_response = self.c.get('/api/brand-logos/1/')
        self.assertEqual(
            get_brand_logo_response.status_code,
            200
        )

        get_all_logos_brand_response = self.c.get(
            '/api/brand-logos/brand/{}/'.format(brand.pk))
        self.assertEqual(
            sorted(get_all_logos_brand_response.json(), key=lambda k: k['id']),
            [
                {
                    "id": 1,
                    "created_at": "2020-04-22T12:00:01Z",
                    "updated_at": "2020-04-22T12:00:01Z",
                    "image": "/media/test/products_brandlogo/test_image.jpg",
                    "height": 300,
                    "width": 300,
                    "total_size": 90000,
                    "alt": "test-image",
                    "scale_name": "original",
                    "file_name": "test_image.jpg",
                    "brand": brand.pk
                },
                {
                    "id": 2,
                    "created_at": "2020-04-22T12:00:01Z",
                    "updated_at": "2020-04-22T12:00:01Z",
                    "image":
                        "/media/test/products_brandlogo/test_image_medium.jpg",
                    "height": 150,
                    "width": 150,
                    "total_size": 22500,
                    "alt": "test-image",
                    "scale_name": "medium",
                    "file_name": "test_image_medium.jpg",
                    "brand": brand.pk
                },
                {
                    "id": 3,
                    "created_at": "2020-04-22T12:00:01Z",
                    "updated_at": "2020-04-22T12:00:01Z",
                    "image":
                        "/media/test/products_brandlogo/test_image_small.jpg",
                    "height": 75,
                    "width": 75,
                    "total_size": 5625,
                    "alt": "test-image",
                    "scale_name": "small",
                    "file_name": "test_image_small.jpg",
                    "brand": brand.pk
                }
            ]
        )

        response = self.c.get('/api/brand-logos/brand/9999999/')
        self.assertEqual(response.status_code, 409)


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
                                          alias='TC')

    @freeze_time("2020-04-22 12:00:01")
    def test_create_campus(self):
        campus_data = {
            'name': 'Test Campus',
            'short_description': 'This is a test of the campus creation',
            'brand': self.brand.pk,
            'vertical': 'education',
            'is_online': False,
            'address1': '123 test ln',
            'address2': 'Ste 300',
            'city': 'Salt Lake City',
            'state': 'UT',
            'postal_code': '84101',
            'phone_type': 'work',
            'phone_number': '8015551234',
            'phone_extension': '473',
            'description': 'Longer description of campus',
            'created_at': datetime.now(),
            'updated_at': datetime.now()
        }

        campus_create_response = self.c.post('/api/campuses/', campus_data)

        self.assertEqual(
            campus_create_response.json(),
            {
                "id": 1,
                "name": "Test Campus",
                "short_description": "This is a test of the campus creation",
                'brand': self.brand.id,
                "brand_data": {'id': self.brand.id, 'name': self.brand.name},
                "vertical": "education",
                "is_online": False,
                "address1": "123 test ln",
                "address2": "Ste 300",
                "city": "Salt Lake City",
                "state": "UT",
                "postal_code": "84101",
                "phone_type": "work",
                "phone_number": "8015551234",
                "phone_extension": "473",
                "description": "Longer description of campus",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                'clients': [],
                'offer_contracts': [],
                'products': []
            }
        )

    @freeze_time("2020-04-22 12:00:01")
    @override_settings(MEDIA_ROOT=os.path.join(settings.PROJECT_ROOT,
                                               "media/test"))
    @override_settings(MEDIA_URL='/media/test/')
    def test_create_campus_images(self):
        campus = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=self.brand, vertical='education', address1='123 test ln',
            address2='Ste 204', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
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
            'campus': campus.pk,
            'scale_name': 'original',
            'file_name': 'test_image'
        }
        add_campus_logo_response = self.c.post('/api/campus-logos/',
                                               imagefield_content)

        self.assertEqual(
            add_campus_logo_response.json(),
            {'id': 1, 'created_at': '2020-04-22T12:00:01Z',
             'updated_at': '2020-04-22T12:00:01Z',
             'image': 'http://tenant.test.com/media/test/products_campuslogo/test_image.jpg',
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'campus': 2}
        )

        get_campus_logo_response = self.c.get('/api/campus-logos/1/')
        self.assertEqual(
            get_campus_logo_response.status_code,
            200
        )

        get_all_logos_campus_response = self.c.get(
            '/api/campus-logos/campus/{}/'.format(campus.pk))
        self.assertEqual(
            sorted(get_all_logos_campus_response.json(), key=lambda k: k['id']),
            [
                {
                    "id": 1,
                    "created_at": "2020-04-22T12:00:01Z",
                    "updated_at": "2020-04-22T12:00:01Z",
                    "image": "/media/test/products_campuslogo/test_image.jpg",
                    "height": 300,
                    "width": 300,
                    "total_size": 90000,
                    "alt": "test-image",
                    "scale_name": "original",
                    "file_name": "test_image.jpg",
                    "campus": campus.pk
                },
                {
                    "id": 2,
                    "created_at": "2020-04-22T12:00:01Z",
                    "updated_at": "2020-04-22T12:00:01Z",
                    "image":
                        "/media/test/products_campuslogo/test_image_medium"
                        ".jpg",
                    "height": 150,
                    "width": 150,
                    "total_size": 22500,
                    "alt": "test-image",
                    "scale_name": "medium",
                    "file_name": "test_image_medium.jpg",
                    "campus": campus.pk
                },
                {
                    "id": 3,
                    "created_at": "2020-04-22T12:00:01Z",
                    "updated_at": "2020-04-22T12:00:01Z",
                    "image":
                        "/media/test/products_campuslogo/test_image_small.jpg",
                    "height": 75,
                    "width": 75,
                    "total_size": 5625,
                    "alt": "test-image",
                    "scale_name": "small",
                    "file_name": "test_image_small.jpg",
                    "campus": campus.pk
                }
            ]
        )

        response = self.c.get('/api/campus-logos/campus/999999999/')
        self.assertEqual(response.status_code, 409)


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
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')

        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, vertical='solar', created_at=datetime.now(),
            updated_at=datetime.now())

    @freeze_time("2020-04-22 12:00:01")
    def test_create_product(self):
        product_data = {
            'name': 'Test Product',
            'short_description': 'This is a test of the product creation',
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'product_group': self.product_group.pk
        }

        product_create_response = self.c.post('/api/products/', product_data)

        self.assertEqual(
            product_create_response.json(),
            {
                "id": 1,
                "name": "Test Product",
                "short_description": "This is a test of the product creation",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "product_group": 1,
                'clients': [],
                'offer_contracts': [],
                'campus_data': None,
                'brand_data': {'id': self.brand.id, 'name': self.brand.name}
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
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')
        self.campus = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=self.brand, vertical='education', address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='longer testing description',
            is_online=False)
        self.area_of_interest = AreaOfInterest.objects.create(
            title='Business & Management')
        self.degree_level = EducationDegreeLevel.objects.create(
            name='Associates')

    @freeze_time("2020-04-22 12:00:01")
    def test_create_education_product(self):
        education_product_data = {
            'name': 'Test Education Product',
            'short_description': 'Testing education product creation',
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'product_group': self.campus.pk,
            'degree_level': self.degree_level.pk,
            'area_of_interest': self.area_of_interest.pk,
            'description': 'longer description for the education product'
        }

        education_product_create_response = self.c.post(
            '/api/education-products/', education_product_data)

        self.assertEqual(
            education_product_create_response.json(),
            {
                "product_group": 1,
                "id": 1,
                "degree_level": 1,
                "area_of_interest": 1,
                "name": "Test Education Product",
                "short_description": "Testing education product creation",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "description": "longer description for the education product",
                'clients': [],
                'offer_contracts': [],
                'campus_data': {'id': self.campus.id, 'name': self.campus.name},
                'brand_data': {'id': self.brand.id, 'name': self.brand.name}
            }
        )


def tearDownModule():
    try:
        shutil.rmtree(os.path.join(settings.PROJECT_ROOT, "media/test"))
    except OSError:
        pass
