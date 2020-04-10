from django.db import models

from products import constants


class Brand(models.Model):
    name = models.CharField(max_length=255, verbose_name='Brand Name')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Brand: {}'.format(self.name)


class Product(models.Model):
    name = models.CharField(max_length=255, verbose_name='Product Name')
    brand = models.ForeignKey('products.Brand', on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Product Content Node: {}'.format(self.name)


class Vertical(models.Model):
    name = models.CharField(max_length=255, verbose_name='Vertical Name')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Vertical: {}'.format(self.name)


class VerticalAttribute(models.Model):
    name = models.CharField(max_length=255,
                            verbose_name='Vertical Attribute Name')
    vertical = models.ForeignKey('products.Vertical',
                                 on_delete=models.CASCADE)
    content_type = models.CharField(max_length=255,
                                    choices=constants.VERTICAL_ATTRIBUTE_CONTENT_TYPE_CHOICES)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Vertical Attribute: {}-{}'.format(self.name, self.content_type)
