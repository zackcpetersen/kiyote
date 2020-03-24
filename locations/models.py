from django.db import models
from mptt.models import MPTTModel, TreeForeignKey
from locations import constants


class Location(MPTTModel):
    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')
    world = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                           blank=True, related_name='world_location_set')
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=255)
    scope = models.CharField(max_length=25, choices=constants.SCOPE_CHOICES)

    def __str__(self):
        if self.scope == constants.SCOPE_PLANET:
            return '{} ({})'.format(self.name, self.pk)
        else:
            return self.name

    @classmethod
    def get_or_create_earth(cls):
        earth_qs = cls.objects.filter(scope=constants.SCOPE_PLANET)
        if earth_qs:
            for earth in earth_qs:
                return earth

        earth = cls.objects.create(name=constants.PLANET_EARTH,
                                   code=constants.PLANET_EARTH.lower(),
                                   scope=constants.SCOPE_PLANET,
                                   parent=None)
        earth.world = earth
        earth.save()
        return earth
