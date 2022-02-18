import hashlib
import json

from django.db import models
from mptt.models import MPTTModel, TreeForeignKey

from locations import constants as location_constants
from locations import exceptions as location_exceptions


class Location(MPTTModel):
    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')
    world = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                           blank=True, related_name='world_location_set')
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=255)
    scope = models.CharField(max_length=25, choices=location_constants.SCOPE_CHOICES)

    class Meta:
        indexes = [
            models.Index(fields=['code', 'scope']),
        ]

    def __str__(self):
        if self.scope == location_constants.SCOPE_PLANET:
            return '{} ({})'.format(self.name, self.pk)
        else:
            return self.name

    @classmethod
    def get_or_create_earth(cls):
        earth_qs = cls.objects.filter(scope=location_constants.SCOPE_PLANET)
        if earth_qs:
            for earth in earth_qs:
                return earth

        earth = cls.objects.create(name=location_constants.PLANET_EARTH,
                                   code=location_constants.PLANET_EARTH.lower(),
                                   scope=location_constants.SCOPE_PLANET,
                                   parent=None)
        earth.world = earth
        earth.save()
        return earth

    @classmethod
    def validate_location(cls, location, ancestors):
        """
        Pass in the location code you would like to validate and the ancestor codes to validate it against
        Method will check that all `ancestors` exist in `check_locations.get_ancestors()`
        This function takes into account duplicate codes for both `location`
        and 'ancestors` (duplicate zips and cities are a problem)
        """
        check_locations = cls.objects.filter(code=location, parent__code__in=ancestors).first()

        if check_locations:
            check_ancestors = list(check_locations.get_ancestors().values_list('code', flat=True))
            valid_locations = [ancestor for ancestor in ancestors if ancestor in check_ancestors]
            if len(valid_locations) == len(ancestors):
                return check_locations
        raise location_exceptions.InvalidLocationException(location, ancestors)


class LocationSetHashManager(models.Manager):
    def get_or_create_by_set(self, location_qs):
        location_hash, location_set = self.hash_location_set(location_qs)
        for ls_hash in self.filter(hash_str=location_hash):
            existing_set = set(json.loads(ls_hash.locations_json))
            if location_set == existing_set:
                return ls_hash

        # No existing hash matched.
        return self.create(hash_str=location_hash,
                           locations_json=json.dumps(list(location_set)))

    @staticmethod
    def hash_location_set(location_qs):
        locations = set([str(loc) for loc in location_qs.values_list('pk', flat=True).order_by('pk')])
        h = hashlib.sha1()
        h.update(",".join(locations).encode())
        return h.hexdigest(), locations


class LocationSetHash(models.Model):
    hash_str = models.CharField(max_length=128)  # support up to SHA512
    locations_json = models.TextField()

    objects = LocationSetHashManager()

    @property
    def location_list(self):
        return json.loads(self.locations_json)
