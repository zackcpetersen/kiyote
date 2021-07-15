from django.contrib import admin

from products.models.core_models import *
from products.models.education_models import *


admin.site.register(Brand, admin.ModelAdmin)
admin.site.register(BrandLogo, admin.ModelAdmin)
admin.site.register(BrandBanner, admin.ModelAdmin)
admin.site.register(Campus, admin.ModelAdmin)
admin.site.register(EducationProduct, admin.ModelAdmin)
admin.site.register(Product, admin.ModelAdmin)
admin.site.register(ProductGroup, admin.ModelAdmin)
admin.site.register(ProductGroupLogo, admin.ModelAdmin)
admin.site.register(ProductGroupBanner, admin.ModelAdmin)
