from django.db import models
from django.db.models import Count
from django.db.models.functions import TruncDay, TruncMonth

from caps.mixins import ContractCapsMixin
from caps.models import Caps
from leads.models import Lead



class ApiIntegrationContractCapsMixin(models.Model, ContractCapsMixin):
    caps = models.OneToOneField(Caps,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True,
                                default=None,
                                related_name='%(class)s')

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if not self.caps:
            self.caps = Caps.objects.create()
        super(ApiIntegrationContractCapsMixin, self).save(*args, **kwargs)
