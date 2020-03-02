from django.db import models


class Client(models.Model):
    name = models.CharField(
        max_length=255, blank=False, db_index=True,
        verbose_name="Client Name")
    slug = models.SlugField(db_index=True)
    organization = models.ForeignKey('organizations.Organization',
                                     on_delete=models.PROTECT)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Client: {}'.format(self.name)
