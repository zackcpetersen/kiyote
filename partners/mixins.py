from django.db import models

from forms.models import Form


class PartnerContractFormMixin(models.Model):
    form = models.OneToOneField(Form, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='partner_contract')

    class Meta:
        abstract = True

