from django.db import models

from neutron.exceptions import ProtectedObjectDeleteException


class AbstractModelMixin(models.Model):
    class Meta:
        abstract = True


class TimestampMixin(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # TODO this wont make all inherited models that use this abstract, will it?
    class Meta:
        abstract = True


class DeletionProtectionMixin(models.Model):
    # TODO test MPTT models too

    class Meta:
        abstract = True

    def delete(self, *args, **kwargs):
        try:
            super(DeletionProtectionMixin, self).delete(*args, **kwargs)
        except models.ProtectedError as e:
            raise ProtectedObjectDeleteException(self, e)
