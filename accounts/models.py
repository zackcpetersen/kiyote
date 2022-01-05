import os
import secrets
import string

from PIL import Image as PILImage
from tempfile import NamedTemporaryFile

from django.core.files import File
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.dispatch import receiver

from accounts.exceptions import ClientRequiredException
from accounts import constants as account_constants
from neutron.controllers.email_controller import EmailController
from products.models.core_models import BaseScalingImage


@receiver(models.signals.pre_save, sender='accounts.User')
def require_client_non_admin(sender, instance, **kwargs):
    if not instance.is_admin and not instance.client:
        raise ClientRequiredException()


models.signals.pre_save.connect(require_client_non_admin, sender='accounts.User')


class CustomUserManager(BaseUserManager):
    def create_user(self, email, first_name, last_name, password=None, is_admin=False, client=None):
        user = self.model(
            email=self.normalize_email(email),
            first_name=first_name,
            last_name=last_name,
            is_admin=is_admin,
            client=client
        )
        if password:
            user.pass_valid = True
            user.set_password(password)
            user.save()
            return user

        email_subj = EmailController.create_account_creation_subject(user.email)
        self.email_rand_pass(user, email_subj)
        return user

    @staticmethod
    def create_random_pass(length=10):
        return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(length))

    def email_rand_pass(self, user, email_sub):
        rand_pass = self.create_random_pass()
        user.set_password(rand_pass)
        user.pass_valid = False
        user.save()
        content = EmailController.create_rand_pass_content(user, rand_pass)
        EmailController.send_email(email_sub, content, [user.email])

    def create_superuser(self, email, first_name, last_name, password):
        user = User(
            email=self.normalize_email(email),
            first_name=first_name,
            last_name=last_name,
        )
        user.is_staff = True
        user.is_admin = True
        user.is_superuser = True
        user.set_password(password)
        user.save()
        return user


class User(AbstractBaseUser, PermissionsMixin):
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = CustomUserManager()

    first_name = models.CharField(max_length=255)
    last_name = models.CharField(max_length=255)
    email = models.EmailField(verbose_name='Email Address', max_length=255,
                              unique=True, db_index=True, )

    pass_valid = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_admin = models.BooleanField(default=False)
    client = models.ForeignKey('clients.Client', blank=True, null=True,
                               on_delete=models.SET_NULL, to_field='id')


class UserAvatar(BaseScalingImage):
    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        related_name='user_avatar'
    )

    def resize_image(self):
        if self.image.closed:
            self.image.open()
        # if image width/height is greater than 500 rescale image
        resized_image = PILImage.open(self.image)
        resized_image.thumbnail((500, 500), PILImage.ANTIALIAS)
        resized_image_name = self.generate_scale_name('resized')
        _, ext = os.path.splitext(resized_image_name)
        tmp_file = NamedTemporaryFile(suffix=ext)
        resized_image.save(tmp_file.name)
        new_image_file = File(tmp_file, name=resized_image_name)
        return new_image_file

    def save(self, *args, **kwargs):
        if self.image.height > 500 or self.image.width > 500:
            self.image = self.resize_image()
        super(UserAvatar, self).save(*args, **kwargs)


class UserChangeLog(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='user_changes')
    action = models.CharField(max_length=40,
                              choices=account_constants.ACTION_CHOICES,
                              default=account_constants.CREATE)
    model_name = models.CharField(max_length=100)
    instance_id = models.IntegerField()
    old_data = models.JSONField(blank=True, null=True)
    new_data = models.JSONField(blank=True, null=True)



