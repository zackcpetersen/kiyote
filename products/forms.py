from django.forms import Form, ModelChoiceField, ModelMultipleChoiceField

from products.models.core_models import Brand, BrandLogo, \
    BrandBanner, ProductGroupLogo, ProductGroupBanner
from products.models.education_models import Campus


class BrandImageForm(Form):
    brand = ModelChoiceField(queryset=Brand.objects.all())


class CampusImageForm(Form):
    campus = ModelChoiceField(queryset=Campus.objects.all())


class BannerProductGroupImageBulkDeleteForm(Form):
    brand_logos = ModelMultipleChoiceField(queryset=BrandLogo.objects.all())
    brand_banners = ModelMultipleChoiceField(queryset=BrandBanner.objects.all())
    product_group_logos = ModelMultipleChoiceField(queryset=ProductGroupLogo.objects.all())
    product_group_banners = ModelMultipleChoiceField(queryset=ProductGroupBanner.objects.all())
