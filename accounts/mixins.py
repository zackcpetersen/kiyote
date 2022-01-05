import json

from django.db import models
from django_currentuser.middleware import get_current_user

from accounts.models import UserChangeLog, User
from accounts.constants import CREATE, UPDATE, DELETE

from neutron.utils import datetime_converter


class UserChangeLogMixin(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if get_current_user() and User.objects.filter(id=get_current_user().id).exists():
            fields = self.__dict__.copy()
            fields.pop('_state')
            log = UserChangeLog(
                user=get_current_user(),
                action=CREATE,
                model_name=self.__class__.__name__,
                new_data=json.dumps(fields, default=datetime_converter)
            )

            if self.pk:
                log.action = UPDATE
                old_fields = self._meta.concrete_model.objects.filter(id=self.pk).values().first()
                log.old_data = json.dumps(old_fields, default=datetime_converter)

            super(UserChangeLogMixin, self).save(*args, **kwargs)

            log.instance_id = self.pk
            log.save()
        else:
            super(UserChangeLogMixin, self).save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if get_current_user() and User.objects.filter(id=get_current_user().id).exists():
            fields = self.__dict__.copy()
            fields.pop('_state')
            log = UserChangeLog(
                user=get_current_user(),
                action=DELETE,
                model_name=self.__class__.__name__,
                instance_id=self.pk,
                new_data=None,
                old_data=json.dumps(fields, default=datetime_converter)
            )
            log.save()
        super(UserChangeLogMixin, self).delete(*args, **kwargs)
