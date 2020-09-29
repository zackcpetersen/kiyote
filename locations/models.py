import hashlib
import json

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


class LocationSetHashManager(models.Manager):
    def get_or_create_by_set(self, location_qs):
        location_hash, location_set = self.hash_location_set(location_qs)
        new_location_set = location_set
        for ls_hash in self.filter(hash_str=location_hash):
            existing_set = set(json.loads(ls_hash.locations_json))
            if new_location_set == existing_set:
                return ls_hash

        # No existing hash matched.
        return self.create(hash_str=location_hash,
                           locations_json=json.dumps(list(location_set)))

    @staticmethod
    def hash_location_set(location_qs):
        locations = set(location_qs.values_list('pk', flat=True))
        location_strings = [str(loc) for loc in sorted(locations)]
        h = hashlib.sha1()
        h.update(",".join(location_strings).encode())
        return h.hexdigest(), locations


class LocationSetHash(models.Model):
    hash_str = models.CharField(max_length=128)  # support up to SHA512
    locations_json = models.TextField()

    objects = LocationSetHashManager()

    @property
    def location_list(self):
        return json.loads(self.locations_json)
