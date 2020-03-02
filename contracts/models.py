from django.db import models

from mptt.models import MPTTModel, TreeForeignKey


class Contract(MPTTModel):
    client = models.ForeignKey('clients.Client', on_delete=models.PROTECT)
    name = models.CharField(max_length=100, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')

    class Meta:
        abstract = True
