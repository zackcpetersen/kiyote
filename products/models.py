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
        return 'Product Content Node: {}-{}'.format(self.name, self.brand.name)


class Vertical(models.Model):
    name = models.CharField(max_length=255, verbose_name='Vertical Name')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Vertical: {}-{}'.format(self.name, self.product.name)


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
        return 'Vertical Attribute: {}-{}-{}'.format(self.name,
                                                     self.content_type,
                                                     self.vertical.name)


class VerticalAttributeContent(models.Model):
    vertical_attribute = models.ForeignKey('products.VerticalAttribute',
                                           on_delete=models.CASCADE)
    text_input = models.CharField(max_length=255, null=True, blank=True)
    textarea_input = models.CharField(max_length=99999, null=True, blank=True)
    integer_input = models.IntegerField(null=True, blank=True)
    boolean_input = models.BooleanField(null=True, blank=True)
    image = models.ImageField(width_field='width', height_field='height',
                              null=True, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Vertical Attribute Content: {}-{}'.format(
            self.vertical_attribute.name,
            self.vertical_attribute.vertical.name)
