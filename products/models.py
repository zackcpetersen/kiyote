from django.db import models


class Product(models.Model):
    name = models.CharField(max_length=255, verbose_name='Product Name')


    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Product Contract: {}'.format(self.name)
