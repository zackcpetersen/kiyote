from django.db import models

from products import constants
from neutron.mixins import AbstractModelMixin
from products.models.core_models import BaseProduct, BaseScalingImage, Product


class AreaOfInterest(AbstractModelMixin, models.Model):
    title = models.CharField(max_length=255)

    def __str__(self):
        return self.title


class CIP(AbstractModelMixin, models.Model):
    code = models.CharField(max_length=10, db_index=True)
    title = models.CharField(max_length=100)
    description = models.TextField()
    scope = models.CharField(max_length=100)
    parent = models.ForeignKey('CIP', related_name='children',
                               null=True, blank=True, default=None,
                               on_delete=models.SET_NULL)
    area_of_interest = models.ManyToManyField('AreaOfInterest', blank=True,
                                              default=None)

    def __str__(self):
        return '[{}]: {}'.format(self.code, self.title)

    class Meta:
        ordering = ('code',)


class EducationDegreeLevel(AbstractModelMixin, models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return '{}'.format(self.name)


class Campus(BaseProduct):
    brand = models.ForeignKey('products.Brand', on_delete=models.PROTECT)
    is_online = models.BooleanField(null=True, blank=True)
    address = models.ForeignKey('products.Address', null=True, blank=True,
                                on_delete=models.SET_NULL)
    phone_type = models.CharField(max_length=100, null=True, blank=True,
                                  choices=constants.PHONE_TYPE_CHOICES,
                                  default=constants.PHONE_WORK)
    phone_number = models.CharField(max_length=100)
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
    campus = models.ForeignKey('products.Campus', on_delete=models.PROTECT)
    cip = models.ForeignKey('CIP', null=True, blank=True,
                            on_delete=models.SET_NULL)
    degree_level = models.ForeignKey('EducationDegreeLevel', null=True,
                                     blank=True, on_delete=models.SET_NULL,
                                     verbose_name='Degree Level')
    description = models.CharField(max_length=9999, null=True, blank=True)
