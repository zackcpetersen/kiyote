from django.contrib import admin

from products.models.core_models import *
from products.models.education_models import *


class BrandAdmin(admin.ModelAdmin):
    pass


class ProductAdmin(admin.ModelAdmin):
    pass


class CampusAdmin(admin.ModelAdmin):
    pass


class EducationProductAdmin(admin.ModelAdmin):
    pass


admin.site.register(Brand, BrandAdmin)
admin.site.register(Product, ProductAdmin)
admin.site.register(Campus, CampusAdmin)
admin.site.register(EducationProduct, EducationProductAdmin)
