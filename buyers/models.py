from django.db import models

from buyers.mixins import BuyerContractFormMixin
from contracts.models import Contract
from forms.models import Form


class BuyerContract(BuyerContractFormMixin, Contract):
    name = models.CharField(max_length=255, verbose_name='Buyer Contract Name')

    def __str__(self):
        return 'Buyer Contract: {}'.format(self.name)

    @property
    def offers(self):
        return len(self.offer_set.all())

    @property
    def inherited_form(self):
        ancestors = self.get_ancestors(include_self=True)
        form_fields = []
        for ancestor in ancestors:
            if ancestor.form:
                form_fields.extend(ancestor.form.fields.all())
        return form_fields


class Offer(models.Model):
    name = models.CharField(max_length=255, verbose_name='Offer Name')

    contract = models.ForeignKey(BuyerContract, on_delete=models.PROTECT)
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Offer: {}'.format(self.name)

    @property
    def form(self):
        return self.contract.inherited_form

