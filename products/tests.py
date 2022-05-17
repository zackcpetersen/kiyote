import shutil

from datetime import datetime
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django_tenants.test.cases import FastTenantTestCase
from django_tenants.test.client import TenantClient
from freezegun import freeze_time

from accounts.models import User
from contracts import constants as contract_constants
from contracts.models import Vertical
from products.api.serializers import ProductGroupRelatedSerializer, ProductRelatedSerializer
from products.constants import employment_constants
from products.models.core_models import *
from products.models.education_models import *
from products.models.employment_models import *


class ProductTests(FastTenantTestCase):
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
        self.brand_employment = Brand.objects.create(name='Amazon')
        self.primary_brand_logo = self.upload_image(pk=self.primary_brand)
        self.secondary_brand_logo = self.upload_image(pk=self.primary_brand)
        self.primary_brand_banner = self.upload_image(pk=self.primary_brand, banner=True)

        self.primary_campus = Campus.objects.create(
            name='Primary Product Group', short_description='TestProductGroup',
            brand=self.primary_brand)

        self.primary_campus_logo = self.upload_image(pk=self.primary_campus, product_group=True)
        self.primary_campus_banner = self.upload_image(pk=self.primary_campus, product_group=True,
                                                              banner=True)
        self.campus = Campus.objects.create(
            name='Test Campus', short_description='testing',
            created_at=datetime.now(), updated_at=datetime.now(),
            brand=self.primary_brand, address1='123 test ln',
            address2='Ste 300', city='Salt Lake City', state='UT',
            postal_code='84101', phone_type='work', phone_number='8015551234',
            phone_extension='1234', description='longer testing description',
            is_online=False)

        self.area_of_interest = education_constants.AREAS_OF_INTEREST[8][0]
        self.degree_level = education_constants.DEGREE_LEVEL[0][0]

        self.employment_vertical = Vertical.objects.create(name=contract_constants.VERTICAL_EMPLOYMENT)
        self.employment_location = EmploymentLocation.objects.create(
            name='Greater Salt Lake', brand=self.brand_employment, is_online=True)
        self.employment_product = EmploymentProduct.objects.create(
            name='Warehouse Worker', product_group=self.employment_location,
            work_type=employment_constants.WORK_TYPE_OTHER)

        self.employment_product_endpoint = '/api/employment-products/'
        self.employment_location_endpoint = '/api/employment-locations/'


    @staticmethod
    @override_settings(MEDIA_ROOT=os.path.join(settings.PROJECT_ROOT,
                                               "media/test"))
    @override_settings(MEDIA_URL='/media/test/')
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
            'product_group_logos': [self.primary_campus_logo.id],
            'product_group_banners': [self.primary_campus_banner.id],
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
                'product_groups': [],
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
             'image': 'http://tenant.fast-test.com{}'.format(brand.logos.first().image.url),
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'brand': brand.pk}
        )

        get_brand_logo_response = self.c.get('/api/brand-logos/{}/'.format(add_brand_logo_response.json().get('id')))
        self.assertEqual(get_brand_logo_response.status_code, 200)

    @freeze_time("2020-04-22 12:00:01")
    def test_create_campus(self):
        campus_data = {
            'name': 'Test Campus',
            'short_description': 'This is a test of the campus creation',
            'brand': self.primary_brand.pk,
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
                'brand': self.primary_brand.id,
                "brand_data": {'id': self.primary_brand.id, 'name': self.primary_brand.name},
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
                'logos': [],
                'type': 'Campus'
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
            brand=self.primary_brand, address1='123 test ln',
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
            {'id': campus.logos.first().id, 'created_at': '2020-04-22T12:00:01Z',
             'updated_at': '2020-04-22T12:00:01Z',
             'image': 'http://tenant.fast-test.com{}'.format(campus.logos.first().image.url),
             'height': 300, 'width': 300, 'total_size': 90000,
             'alt': 'test-image', 'scale_name': 'original',
             'file_name': 'test_image.jpg', 'product_group': campus.pk}
        )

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
                'product_group_data': {'id': self.campus.id, 'name': self.campus.name},
                'brand_data': {'id': self.primary_brand.id, 'name': self.primary_brand.name},
                'type': last_product.__class__.__name__
            }
        )

    def test_employment_vertical_vendability(self):
        base_product = Product.objects.get(pk=self.employment_product.pk)
        lead_data = {'work_type': [employment_constants.WORK_TYPE_OTHER]}
        vendability, exceptions = base_product.is_vendable(lead_data)
        self.assertTrue(vendability)

        lead_data['work_type'] = employment_constants.WORK_TYPE_OPTIONS
        vendability, exceptions = base_product.is_vendable(lead_data)
        self.assertFalse(vendability)

    def test_product_related_methods(self):
        employment_base_product = Product.objects.get(pk=self.employment_product.pk)
        product_type = employment_base_product.get_product_type
        self.assertTrue(isinstance(product_type, EmploymentProduct))

        serializer = ProductRelatedSerializer(employment_base_product)
        self.assertEqual(serializer.data.get('work_type'), employment_constants.WORK_TYPE_OTHER)

    def test_product_group_related_methods(self):
        employment_location_base_group = ProductGroup.objects.get(pk=self.employment_location.pk)
        product_group_type = employment_location_base_group.get_product_group_type
        self.assertTrue(isinstance(product_group_type, EmploymentLocation))

        serializer = ProductGroupRelatedSerializer(employment_location_base_group)
        self.assertTrue(serializer.data.get('is_online'))

    def test_employment_serializers(self):
        data = {'work_type': employment_constants.WORK_TYPE_OTHER,
                'product_group': self.employment_location.pk,
                'name': 'Event Coordinator'}
        response = self.c.post(self.employment_product_endpoint, data)
        parsed_response = response.json()
        parsed_response.pop('created_at')
        parsed_response.pop('updated_at')
        employment_product = EmploymentProduct.objects.last()
        expected = {'id': employment_product.pk,
                    'clients': [],
                    'offer_contracts': [],
                    'product_group_data': {'id': employment_product.product_group.pk,
                                           'name': employment_product.product_group.name},
                    'brand_data': {'id': employment_product.product_group.brand.pk,
                                   'name': employment_product.product_group.brand.name},
                    'type': employment_product.__class__.__name__,
                    'name': employment_product.name,
                    'short_description': employment_product.short_description,
                    'work_type': employment_product.work_type,
                    'product_group': employment_product.product_group.pk}
        self.assertEqual(response.json(), expected)

        data = {'brand': self.brand_employment.pk,
                'name': 'employment location'}
        response = self.c.post(self.employment_location_endpoint, data)
        parsed_response = response.json()
        parsed_response.pop('created_at')
        parsed_response.pop('updated_at')
        employment_location = EmploymentLocation.objects.last()
        expected = {'id': employment_location.pk,
                    'name': employment_location.name,
                    'short_description': employment_location.short_description,
                    'brand': employment_location.brand.pk,
                    'is_online': employment_location.is_online,
                    'address1': employment_location.address1,
                    'address2': employment_location.address2,
                    'city': employment_location.city,
                    'state': employment_location.state,
                    'postal_code': employment_location.postal_code,
                    'phone_type': employment_location.phone_type,
                    'phone_number': employment_location.phone_number,
                    'phone_extension': employment_location.phone_extension,
                    'description': employment_location.description,
                    'brand_data': {'id': employment_location.brand.pk, 'name': employment_location.brand.name},
                    'clients': [],
                    'logos': [],
                    'banners': [],
                    'products': [],
                    'offer_contracts': [],
                    'type': employment_location.__class__.__name__}

        self.assertEqual(parsed_response, expected)


def tearDownModule():
    try:
        shutil.rmtree(os.path.join(settings.PROJECT_ROOT, "media/test"))
    except OSError:
        pass
