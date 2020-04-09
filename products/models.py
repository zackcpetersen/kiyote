from django.db import models

from products import constants


class Brand(models.Model):
    name = models.CharField(max_length=255, verbose_name='Product Name')


class Product(models.Model):
    name = models.CharField(max_length=255, verbose_name='Product Name')
    brand = models.ForeignKey('products.Brand', on_delete=models.SET_NULL)
    vertical = models.ForeignKey('products.Vertical',
                                 on_delete=models.SET_NULL)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Product Content Node: {}'.format(self.name)


class Vertical(models.Model):
    name = models.CharField(max_length=255, verbose_name='Vertical Name')
    attributes = models.ManyToManyField('products.VerticalAttribute')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Vertical: {}'.format(self.name)


class VerticalAttribute(models.Model):
    name = models.CharField(max_length=255,
                            verbose_name='Vertical Attribute Name')
    content_type = models.CharField(max_length=255,
                                    choices=constants.VERTICAL_ATTRIBUTE_CONTENT_TYPE_CHOICES)
