from django.db import models

from buyers.mixins import BuyerContractFormMixin, BuyerContractCapsMixin, \
    BuyerContractSuppressionMixin, BuyerContractGeosMixin
from contracts.models import Contract


class BuyerContract(BuyerContractFormMixin, BuyerContractCapsMixin,
                    BuyerContractSuppressionMixin, BuyerContractGeosMixin,
                    Contract):

    def __str__(self):
        return '{} ({})'.format(self.name, self.pk)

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


    def is_vendable(self, data, postal_code, partner_contract):
        is_suppressed, suppression_exceptions = self.is_suppressed(partner_contract, False)
        is_capped, caps_exceptions = self.is_capped(False)
        is_form_valid, forms_exceptions = self.search_form_is_valid(data, False)
        has_postal_code, geos_exceptions = self.has_postal_code(postal_code, False)
        vendability = all([is_form_valid,
                           not is_suppressed,
                           not is_capped,
                           has_postal_code])
        exceptions = forms_exceptions, suppression_exceptions + caps_exceptions + geos_exceptions
        return vendability, exceptions

    def save(self, *args, **kwargs):
        super(BuyerContract, self).save(*args, **kwargs)


class Offer(models.Model):
    name = models.CharField(max_length=255, verbose_name='Offer Name')

    contract = models.ForeignKey(BuyerContract, on_delete=models.PROTECT)
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Offer: {}'.format(self.name)

    @property
    def active(self):
        pass

    @property
    def form(self):
        return self.contract.inherited_form

