import os
from django.core.files import File
from django.db import models
from PIL import Image as PILImage
from tempfile import NamedTemporaryFile

from neutron.mixins import DeletionProtectionMixin, TimestampMixin
from products.constants import product_constants


def _get_file_path(self, filename):
    # dynamically creates image path based on database table name for self
    return os.path.normpath(os.path.join(
        self._meta.db_table, os.path.basename(filename)))


class BaseProduct(TimestampMixin, DeletionProtectionMixin, models.Model):
    name = models.CharField(max_length=255)
    short_description = models.CharField(
        'Short Description', max_length=140, blank=True, null=True)

    class Meta:
        abstract = True


class BaseImage(TimestampMixin, models.Model):
    image = models.ImageField(upload_to=_get_file_path,
                              height_field='height', width_field='width')
    height = models.PositiveIntegerField(editable=False)
    width = models.PositiveIntegerField(editable=False)
    total_size = models.PositiveIntegerField(editable=False)
    alt = models.CharField(max_length=255, null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.height and self.width:
            self.total_size = self.height * self.width
        super(BaseImage, self).save()

    class Meta:
        abstract = True


class BaseScalingImage(BaseImage):
    scale_name = models.CharField(max_length=100, default='original',
                                  editable=False)
    file_name = models.CharField(max_length=100, editable=False)

    def save(self, *args, **kwargs):
        # set filename to uploaded image name
        self.file_name = self.image.name
        super(BaseScalingImage, self).save(*args, **kwargs)

    def scale_image(self, ratio):
        # returns a new PILImage object based on scale ratio to be saved later
        if self.image.closed:
            self.image.open()
        return PILImage.open(self.image).resize((int(
            float(self.image.width) * ratio), int(
            float(self.image.height) * ratio),), PILImage.ANTIALIAS)

    def create_scaled_image(self, scale_name, new_image_file):
        # logos/banners override to include brand/campus
        return self.__class__.objects.create(
            image=new_image_file, alt=self.alt, scale_name=scale_name)

    def generate_scale_name(self, scale_name):
        # required to change image filename for each scale size
        old_name, ext = os.path.splitext(self.image.name)
        if '/' in old_name:
            _, old_name = old_name.split('/')
        return '{0}_{1}{2}'.format(old_name, scale_name, ext)

    def create_scales(self):
        # post_save signals call create_scales
        if hasattr(self, 'scales'):
            for scale_name, ratio in self.scales:
                new_image = self.scale_image(ratio)
                new_name = self.generate_scale_name(scale_name)
                _, ext = os.path.splitext(new_name)
                tmp_file = NamedTemporaryFile(suffix=ext)
                new_image.save(tmp_file.name)
                new_image_file = File(tmp_file, name=new_name)
                self.create_scaled_image(
                    scale_name, new_image_file)

    def delete_scaled_images(self):
        # delete scaled images associated with parent (original) image
        if hasattr(self, 'scales'):
            for scale_name, ratio in self.scales:
                new_name = self.generate_scale_name(scale_name)
                self.__class__.objects.filter(image=new_name, alt=self.alt,
                                              scale_name=scale_name).delete()

    def is_original(self):
        # checks if self is original image scale
        return self.scale_name == product_constants.IMAGE_ORIGINAL_NAME

    class Meta:
        abstract = True


class Brand(BaseProduct):
    alias = models.CharField(max_length=255, null=True, blank=True)
    website = models.CharField(max_length=1000, null=True, blank=True)

    def __str__(self):
        return 'Brand: {}'.format(self.name)


class BrandLogo(BaseScalingImage):
    brand = models.ForeignKey(Brand, related_name='logos',
                              on_delete=models.PROTECT)
    scales = product_constants.BRAND_LOGO_SCALES

    def create_scaled_image(self, scale_name, new_image_file):
        # override of BaseScalingImage create_scaled_image to include brand
        return self.__class__.objects.create(
            image=new_image_file, alt=self.alt, scale_name=scale_name,
            brand=self.brand)


class BrandBanner(BaseScalingImage):
    brand = models.ForeignKey(Brand, related_name='banners',
                              on_delete=models.CASCADE)
    scales = product_constants.BRAND_BANNER_SCALES

    def create_scaled_image(self, scale_name, new_image_file):
        # override of BaseScalingImage create_scaled_image to include brand
        return self.__class__.objects.create(
            image=new_image_file, alt=self.alt, scale_name=scale_name,
            brand=self.brand)


class ProductGroup(BaseProduct):
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT)

    def __str__(self):
        return 'Product Group: {}'.format(self.name)

    @property
    def get_product_group_type(self):
        if hasattr(self, 'campus'):
            return self.campus
        else:
            return self


class ProductGroupLogo(BaseScalingImage):
    product_group = models.ForeignKey(ProductGroup, related_name='logos',
                                      on_delete=models.CASCADE)
    scales = product_constants.PRODUCT_GROUP_LOGO_SCALES

    def create_scaled_image(self, scale_name, new_image_file):
        # override of BaseScalingImage create_scaled_image to include campus
        return self.__class__.objects.create(
            image=new_image_file, alt=self.alt, scale_name=scale_name,
            product_group=self.product_group)


class ProductGroupBanner(BaseScalingImage):
    product_group = models.ForeignKey(ProductGroup, related_name='banners',
                                      on_delete=models.CASCADE)
    scales = product_constants.PRODUCT_GROUP_BANNER_SCALES

    def create_scaled_image(self, scale_name, new_image_file):
        # override of BaseScalingImage create_scaled_image to include campus
        return self.__class__.objects.create(
            image=new_image_file, alt=self.alt, scale_name=scale_name,
            product_group=self.product_group)


class Product(BaseProduct):
    product_group = models.ForeignKey(ProductGroup, on_delete=models.PROTECT)

    def __str__(self):
        return 'Product {}: {}-{}'.format(self.pk, self.name, self.product_group.name)

    @property
    def get_product_type(self):
        if hasattr(self, 'educationproduct'):
            return self.educationproduct
        if hasattr(self, 'employmentproduct'):
            return self.employmentproduct
        raise Exception('Unexpected subclass of Product model')

    def is_vendable(self, data):
        if hasattr(self, 'educationproduct'):
            is_vendable, exceptions = self.educationproduct.is_vendable(data)
            return True, [] if is_vendable else False, exceptions
        elif hasattr(self, 'employmentproduct'):
            is_vendable, exceptions = self.employmentproduct.is_vendable(data)
            return True, [] if is_vendable else False, exceptions
        raise Exception('Unexpected subclass of Product model')
