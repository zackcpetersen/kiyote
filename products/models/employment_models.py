from django.db import models

from products.constants import employment_constants
from products.constants import product_constants
from products.exceptions import ProductException
from products.models.core_models import Product, ProductGroup


# class EmploymentLocation(ProductGroup):
#     is_online = models.BooleanField(null=True, blank=True)
#     address1 = models.CharField("Address", max_length=100, null=True,
#                                 blank=True)
#     address2 = models.CharField("Address line 2", max_length=100, null=True,
#                                 blank=True)
#     city = models.CharField(max_length=100, null=True, blank=True)
#     state = models.CharField(max_length=100, null=True, blank=True)
#     postal_code = models.CharField(max_length=15, null=True, blank=True)
#     phone_type = models.CharField(max_length=100, null=True, blank=True,
#                                   choices=product_constants.PHONE_TYPE_CHOICES,
#                                   default=product_constants.PHONE_WORK)
#     phone_number = models.CharField(max_length=100, null=True, blank=True)
#     phone_extension = models.CharField(max_length=100, null=True, blank=True)
#     description = models.CharField(max_length=9999, null=True, blank=True)
#
#
# class EmploymentProduct(Product):
#     work_type = models.CharField(max_length=255, choices=employment_constants.WORK_TYPE_OPTIONS)
#
#     def has_work_type(self, work_type):
#         if self.work_type == work_type:
#             return True, []
#         return False, [ProductException(self, 'work_type', work_type)]
#
#     def is_vendable(self, data):
#         has_work_type, work_type_exceptions = self.has_work_type(data.get('work_type'))
#
#         vendability = all([has_work_type, ])
#         exceptions = work_type_exceptions
#
#         return vendability, exceptions
