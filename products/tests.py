import shutil

from datetime import datetime
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django_tenants.test.cases import TenantTestCase
from django_tenants.test.client import TenantClient
from freezegun import freeze_time

from accounts.models import User
from contracts import constants as contract_constants
from products.constants import education_constants
from products.models.core_models import *
from products.models.education_models import *


class BrandApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test', is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        # This is the setup specifically for testing bulk delete logos/banners
        self.primary_brand = Brand.objects.create(name='Primary Brand',
                                                  short_description='TestBrand', alias='TC')
        self.primary_brand_logo = self.upload_image(pk=self.primary_brand)
        self.secondary_brand_logo = self.upload_image(pk=self.primary_brand)
        self.primary_brand_banner = self.upload_image(pk=self.primary_brand, banner=True)

        self.primary_product_group = ProductGroup.objects.create(
            name='Primary Product Group', short_description='TestProductGroup',
            brand=self.primary_brand)

        self.primary_product_group_logo = self.upload_image(pk=self.primary_product_group, product_group=True)
        self.primary_product_group_banner = self.upload_image(pk=self.primary_product_group, product_group=True,
                                                              banner=True)

    @staticmethod
    def upload_image(pk, product_group=False, banner=False):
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
            'scale_name': 'original',
            'file_name': 'test_image'
        }

        # determines what kind of image to create
        if product_group:
            imagefield_content['product_group'] = pk
            if banner:
                return ProductGroupBanner.objects.create(**imagefield_content)
            else:
                return ProductGroupLogo.objects.create(**imagefield_content)
        else:
            imagefield_content['brand'] = pk
            if banner:
                return BrandBanner.objects.create(**imagefield_content)
            else:
                return BrandLogo.objects.create(**imagefield_content)

    def test_brand_product_group_bulk_image_delete(self):

        image_pks = {
            'brand_logos': [self.primary_brand_logo.id, self.secondary_brand_logo.id],
            'brand_banners': [self.primary_brand_banner.id],
            'product_group_logos': [self.primary_product_group_logo.id],
            'product_group_banners': [self.primary_product_group_banner.id],
        }

        bulk_delete_response = self.c.post('/api/product_brand_image_bulk/', image_pks)
        # Check to make sure our response is correct
        self.assertEqual(image_pks, bulk_delete_response.data)

        # Confirm the images were deleted
        with self.assertRaises(models.ObjectDoesNotExist):
            BrandLogo.objects.get(pk=self.primary_brand_logo.id)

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
        brand = Brand.objects.last()

        self.assertEqual(
            brand_create_response.json(),
            {
                "id": brand.id,
                "name": brand.name,
                "short_description": brand.short_description,
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "alias": "TB",
                "website": "www.testbrand.com",
                'clients': [],
                'offer_contracts': [],
                'products': [],
                'campuses': [],
                'banners': [],
                'logos': []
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
            {'id': brand.logos.first().id, 'created_at': '2020-04-22T12:00:01Z',
             'updated_at': '2020-04-22T12:00:01Z',
             'image': 'http://tenant.test.com/media/test/products_brandlogo/test_image.jpg',
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'brand': brand.pk}
        )

        get_brand_logo_response = self.c.get('/api/brand-logos/{}/'.format(add_brand_logo_response.json().get('id')))
        self.assertEqual(
            get_brand_logo_response.status_code,
            200)


class CampusApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test', is_admin=True)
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
            'vertical': contract_constants.VERTICAL_EDUCATION,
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
                "id": Campus.objects.last().id,
                "name": "Test Campus",
                "short_description": "This is a test of the campus creation",
                'brand': self.brand.id,
                "brand_data": {'id': self.brand.id, 'name': self.brand.name},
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
                'products': [],
                'banners': [],
                'logos': []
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
            brand=self.brand, address1='123 test ln',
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
            'product_group': campus.pk,
            'scale_name': 'original',
            'file_name': 'test_image'
        }
        add_campus_logo_response = self.c.post('/api/product-group-logos/',
                                               imagefield_content)

        self.assertEqual(
            add_campus_logo_response.json(),
            {'id': ProductGroupLogo.objects.first().id, 'created_at': '2020-04-22T12:00:01Z',
             'updated_at': '2020-04-22T12:00:01Z',
             'image': 'http://tenant.test.com/media/test/products_productgrouplogo/test_image.jpg',
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'product_group': campus.pk}
        )

        get_campus_logo_response = self.c.get('/api/product-group-logos/1/')
        self.assertEqual(
            get_campus_logo_response.status_code,
            200)


class ProductApiTests(TenantTestCase):
    def setUp(self):
        self.maxDiff = None
        user = User.objects.create_user(email='test@gmail.com',
                                        first_name='test', last_name='test',
                                        password='test', is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')

        self.product_group = ProductGroup.objects.create(
            name='Test Product Group', short_description='testing',
            brand=self.brand, created_at=datetime.now(),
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
        last_product = Product.objects.last()

        self.assertEqual(
            product_create_response.json(),
            {
                "id": last_product.id,
                "name": "Test Product",
                "short_description": "This is a test of the product creation",
                "created_at": "2020-04-22T12:00:01Z",
                "updated_at": "2020-04-22T12:00:01Z",
                "product_group": last_product.product_group.id,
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
                                        password='test', is_admin=True)
        self.c = TenantClient(self.tenant)
        self.c.force_login(user)

        self.brand = Brand.objects.create(
            name='Test Brand', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(), alias='TC')
        self.campus = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=self.brand, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='longer testing description',
            is_online=False)
        self.area_of_interest = education_constants.AREAS_OF_INTEREST[8][0]
        self.degree_level = education_constants.DEGREE_LEVEL[0][0]

    @freeze_time("2020-04-22 12:00:01")
    def test_create_education_product(self):
        education_product_data = {
            'name': 'Test Education Product',
            'short_description': 'Testing education product creation',
            'created_at': datetime.now(),
            'updated_at': datetime.now(),
            'product_group': self.campus.pk,
            'degree_level': self.degree_level,
            'area_of_interest': self.area_of_interest,
            'description': 'longer description for the education product'
        }

        education_product_create_response = self.c.post(
            '/api/education-products/', education_product_data)
        last_product = EducationProduct.objects.last()

        self.assertEqual(
            education_product_create_response.json(),
            {
                "product_group": last_product.product_group.id,
                "id": last_product.id,
                "degree_level": self.degree_level,
                "area_of_interest": self.area_of_interest,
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
