from django.db import models

from products.constants import employment_constants
from products.models.core_models import Product, ProductGroup


class EmploymentProduct(Product):
    work_type = models.CharField(max_length=255, choices=employment_constants.WORK_TYPE_OPTIONS)

    # TODO add vendability checks -- see EducationProduct
    #  add employment product CRUD
    #  employment product tests
