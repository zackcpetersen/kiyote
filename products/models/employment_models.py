from django.db import models

from products.constants import employment_constants
from products.exceptions import ProductException
from products.models.core_models import Product


class EmploymentProduct(Product):
    work_type = models.CharField(max_length=255, choices=employment_constants.WORK_TYPE_OPTIONS)

    def has_work_type(self, work_type):
        if self.work_type == work_type:
            return True, []
        return False, [ProductException(self, 'work_type', work_type)]

    def is_vendable(self, data):
        has_work_type, work_type_exceptions = self.has_work_type(data.get('work_type'))

        vendability = all([has_work_type, ])
        exceptions = work_type_exceptions

        return vendability, exceptions

    # TODO employment product tests, offer why form
