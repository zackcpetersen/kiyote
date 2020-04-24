from django.db.models.signals import post_save
from django.dispatch import receiver

from products.models.core_models import BrandLogo, BrandBanner
from products.models.education_models import CampusLogo, CampusBanner


@receiver(post_save, sender=BrandLogo)
@receiver(post_save, sender=BrandBanner)
@receiver(post_save, sender=CampusLogo)
@receiver(post_save, sender=CampusBanner)
def create_scales_signal_receiver(sender, instance, created, **kwargs):
    # the raw check prevents signals from running while importing fixtures
    if created and instance.is_original() and not kwargs.get('raw', False):
        instance.create_scales()


post_save.connect(create_scales_signal_receiver, sender=BrandLogo)
post_save.connect(create_scales_signal_receiver, sender=BrandBanner)
post_save.connect(create_scales_signal_receiver, sender=CampusLogo)
post_save.connect(create_scales_signal_receiver, sender=CampusBanner)
