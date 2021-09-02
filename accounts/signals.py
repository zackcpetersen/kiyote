from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import UserAvatar


@receiver(post_save, sender=UserAvatar)
def create_image_scales(sender, instance, created, **kwargs):
    # the raw check prevents signals from running while importing fixtures
    if created and instance.is_original() and not kwargs.get('raw', False):
        instance.create_scales()


post_save.connect(create_image_scales, sender=UserAvatar)
