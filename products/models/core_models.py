from django.db import models

from PIL import Image as PILImage
from products import constants


class BaseProduct(models.Model):
    name = models.CharField(max_length=255)
    short_description = models.CharField(
        'Short Description', max_length=140, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Brand(BaseProduct):
    alias = models.CharField(max_length=255, null=True, blank=True)
    vertical = models.CharField(max_length=255,
                                choices=constants.VERTICAL_CHOICES)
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

    def __str__(self):
        return 'Brand: {}-{}'.format(self.name, self.vertical)


class Product(BaseProduct):
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT)

    def __str__(self):
        return 'Product: {}-{}'.format(self.name, self.brand.name)
