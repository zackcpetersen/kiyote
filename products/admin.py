from django.contrib import admin

from products.models import *


class BrandAdmin(admin.ModelAdmin):
    pass


class ProductAdmin(admin.ModelAdmin):
    pass


class VerticalAdmin(admin.ModelAdmin):
    pass


class VerticalAttributeAdmin(admin.ModelAdmin):
    pass


class VerticalAttributeContentAdmin(admin.ModelAdmin):
    pass


admin.site.register(Brand, BrandAdmin)
admin.site.register(Product, ProductAdmin)
admin.site.register(Vertical, VerticalAdmin)
admin.site.register(VerticalAttribute, VerticalAttributeAdmin)
admin.site.register(VerticalAttributeContent, VerticalAttributeContentAdmin)
