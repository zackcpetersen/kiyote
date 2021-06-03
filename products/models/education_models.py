from django.db import models

from products import constants
from neutron.mixins import AbstractModelMixin
from products.exceptions import EducationProductAreaOfInterestException, \
    EducationProductDegreeLevelException
from products.models.core_models import BaseScalingImage, Product, ProductGroup
# TODO I think AOI shouldn't live in search
from search import constants as search_constants


# class AreaOfInterest(AbstractModelMixin, models.Model):
#     title = models.CharField(max_length=255)
#
#     def __str__(self):
#         return 'Area of Interest: {}'.format(self.title)
#
#
# class EducationDegreeLevel(AbstractModelMixin, models.Model):
#     name = models.CharField(max_length=255, unique=True)
#
#     def __str__(self):
#         return 'Education Degree Level: {}'.format(self.name)


class Campus(ProductGroup):
    is_online = models.BooleanField(null=True, blank=True)
    address1 = models.CharField("Address", max_length=100, null=True,
                                blank=True)
    address2 = models.CharField("Address line 2", max_length=100, null=True,
                                blank=True)
    city = models.CharField(max_length=100, null=True, blank=True)
    state = models.CharField(max_length=100, null=True, blank=True)
    postal_code = models.CharField(max_length=15, null=True, blank=True)
    phone_type = models.CharField(max_length=100, null=True, blank=True,
                                  choices=constants.PHONE_TYPE_CHOICES,
                                  default=constants.PHONE_WORK)
    phone_number = models.CharField(max_length=100, null=True, blank=True)
    phone_extension = models.CharField(max_length=100, null=True, blank=True)
    description = models.CharField(max_length=9999, null=True, blank=True)

    def __str__(self):
        return 'Campus: {}'.format(self.name)


class CampusLogo(BaseScalingImage):
    campus = models.ForeignKey(Campus, related_name='logos',
                               on_delete=models.PROTECT)
    scales = constants.CAMPUS_LOGO_SCALES

    def create_scaled_image(self, scale_name, new_image_file):
        # override of BaseScalingImage create_scaled_image to include campus
        return self.__class__.objects.create(
            image=new_image_file, alt=self.alt, scale_name=scale_name,
            campus=self.campus)


class CampusBanner(BaseScalingImage):
    campus = models.ForeignKey(Campus, related_name='banners',
                               on_delete=models.PROTECT)
    scales = constants.CAMPUS_BANNER_SCALES

    def create_scaled_image(self, scale_name, new_image_file):
        # override of BaseScalingImage create_scaled_image to include campus
        return self.__class__.objects.create(
            image=new_image_file, alt=self.alt, scale_name=scale_name,
            campus=self.campus)


class EducationProduct(Product):
    area_of_interest = models.ForeignKey('AreaOfInterest', null=True,
                                         blank=True, on_delete=models.SET_NULL)
    degree_level = models.ForeignKey('EducationDegreeLevel', null=True,
                                     blank=True, on_delete=models.SET_NULL,
                                     verbose_name='Degree Level')
    description = models.CharField(max_length=9999, null=True, blank=True)

    def has_area_of_interest(self, area_of_interest):
        if area_of_interest:
            if self.area_of_interest.pk == area_of_interest.pk:
                return True, []
            return False, [EducationProductAreaOfInterestException(
                self, area_of_interest.pk)]
        return True, []

    def has_degree_level(self, degree_level):
        if degree_level:
            if self.degree_level.pk == degree_level.pk:
                return True, []
            return False, [EducationProductDegreeLevelException(
                self, degree_level.pk)]
        return True, []

    def is_vendable(self, data):
        has_area_of_interest, area_of_interest_exceptions = self.has_area_of_interest(data.get(
            'area_of_interest'))
        has_degree_level, degreelvl_exceptions = self.has_degree_level(
            data.get('degree_level'))
        vendability = all([has_area_of_interest, has_degree_level])
        exceptions = area_of_interest_exceptions + degreelvl_exceptions

        return vendability, exceptions
