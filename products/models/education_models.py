from django.db import models

from products import constants
from products.models.core_models import BaseProduct, Product


class Campus(BaseProduct):
    brand = models.ForeignKey('products.Brand', on_delete=models.PROTECT)
    address = models.CharField(max_length=1000, null=True, blank=True)
    phone_type = models.CharField(max_length=100, null=True, blank=True,
                                  choices=constants.PHONE_TYPE_CHOICES,
                                  default=constants.PHONE_WORK)
    phone_number = models.CharField(max_length=100)
    phone_extension = models.CharField(max_length=100, null=True, blank=True)

    logo = models.ImageField(upload_to='logos', height_field='logo_height',
                             width_field='logo_width', null=True, blank=True)
    logo_height = models.PositiveIntegerField(null=True, blank=True)
    logo_width = models.PositiveIntegerField(null=True, blank=True)
    banner = models.ImageField(upload_to='banners',
                               height_field='banner_height',
                               width_field='banner_width',
                               null=True, blank=True)
    banner_height = models.PositiveIntegerField(null=True, blank=True)
    banner_width = models.PositiveIntegerField(null=True, blank=True)

    description = models.CharField(max_length=9999, null=True, blank=True)


class EducationProduct(Product):
    campus = models.ForeignKey('products.Campus', on_delete=models.PROTECT)
    description = models.CharField(max_length=9999, null=True, blank=True)
