from django.contrib import admin

from products.models.core_models import *
from products.models.education_models import *


class AreaOfInterestAdmin(admin.ModelAdmin):
    pass


class EducationDegreeLevelAdmin(admin.ModelAdmin):
    pass


class BrandAdmin(admin.ModelAdmin):
    pass


class BrandLogoAdmin(admin.ModelAdmin):
    pass


class BrandBannerAdmin(admin.ModelAdmin):
    pass


class ProductAdmin(admin.ModelAdmin):
    pass


class ProductGroupAdmin(admin.ModelAdmin):
    pass


class CampusAdmin(admin.ModelAdmin):
    pass


class CampusLogoAdmin(admin.ModelAdmin):
    pass


class CampusBannerAdmin(admin.ModelAdmin):
    pass


class EducationProductAdmin(admin.ModelAdmin):
    pass


admin.site.register(AreaOfInterest, AreaOfInterestAdmin)
admin.site.register(EducationDegreeLevel, EducationDegreeLevelAdmin)
admin.site.register(Brand, BrandAdmin)
admin.site.register(BrandLogo, BrandLogoAdmin)
admin.site.register(BrandBanner, BrandBannerAdmin)
admin.site.register(Product, ProductAdmin)
admin.site.register(ProductGroup, ProductGroupAdmin)
admin.site.register(Campus, CampusAdmin)
admin.site.register(CampusLogo, CampusLogoAdmin)
admin.site.register(CampusBanner, CampusBannerAdmin)
admin.site.register(EducationProduct, EducationProductAdmin)
