from django.db import models

from forms.models import Form


class BuyerContractFormMixin(models.Model):
    form = models.OneToOneField(Form, on_delete=models.SET_NULL, null=True,
                                default=None, blank=True,
                                related_name='buyer_contract')

    class Meta:
        abstract = True
