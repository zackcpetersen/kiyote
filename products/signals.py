from django.db.models.signals import post_save
from django.dispatch import receiver

from products.models.core_models import BrandLogo, BrandBanner, \
    ProductGroupBanner, ProductGroupLogo


@receiver(post_save, sender=BrandLogo)
@receiver(post_save, sender=BrandBanner)
@receiver(post_save, sender=ProductGroupLogo)
@receiver(post_save, sender=ProductGroupBanner)
def create_image_scales(sender, instance, created, **kwargs):
    # the raw check prevents signals from running while importing fixtures
    if created and instance.is_original() and not kwargs.get('raw', False):
        instance.create_scales()


post_save.connect(create_image_scales, sender=BrandLogo)
post_save.connect(create_image_scales, sender=BrandBanner)
post_save.connect(create_image_scales, sender=ProductGroupLogo)
post_save.connect(create_image_scales, sender=ProductGroupBanner)
