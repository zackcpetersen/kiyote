from django.contrib import admin

from products.models import core_models
from products.models import education_models
from products.models import employment_models

admin.site.register(core_models.Brand, admin.ModelAdmin)
admin.site.register(core_models.BrandLogo, admin.ModelAdmin)
admin.site.register(core_models.BrandBanner, admin.ModelAdmin)
admin.site.register(core_models.Product, admin.ModelAdmin)
admin.site.register(core_models.ProductGroup, admin.ModelAdmin)
admin.site.register(core_models.ProductGroupLogo, admin.ModelAdmin)
admin.site.register(core_models.ProductGroupBanner, admin.ModelAdmin)
admin.site.register(education_models.Campus, admin.ModelAdmin)
admin.site.register(education_models.EducationProduct, admin.ModelAdmin)
admin.site.register(employment_models.EmploymentProduct, admin.ModelAdmin)
admin.site.register(employment_models.EmploymentLocation, admin.ModelAdmin)
