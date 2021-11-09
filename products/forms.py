from django.forms import Form, ModelChoiceField, ModelMultipleChoiceField

from products.models.core_models import BrandLogo, \
    BrandBanner, ProductGroupLogo, ProductGroupBanner


class BannerProductGroupImageBulkDeleteForm(Form):
    brand_logos = ModelMultipleChoiceField(queryset=BrandLogo.objects.all())
    brand_banners = ModelMultipleChoiceField(queryset=BrandBanner.objects.all())
    product_group_logos = ModelMultipleChoiceField(queryset=ProductGroupLogo.objects.all())
    product_group_banners = ModelMultipleChoiceField(queryset=ProductGroupBanner.objects.all())
