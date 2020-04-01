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

    def check_inherited_form_rules(self):
        ancestors = self.get_ancestors(include_self=False)
        base_form_fields = [field.get_type_field.base_field
                            for field in self.form.fields.all()]
        for ancestor in ancestors:
            for ancestor_field in ancestor.form.fields.all():
                if ancestor_field.get_type_field.base_field in base_form_fields:
                    raise TypeError("{} Already exists in {}.".format(
                        ancestor_field.get_type_field.base_field.name, ancestor)
                    )

    def is_vendable(self, data, postal_code, partner_contract):
        is_suppressed, suppression_exceptions = self.is_suppressed(partner_contract, False)
        bc_is_capped, bc_caps_exceptions = self.is_capped(check_ancestors=False)
        cr_is_capped, cr_caps_exceptions = self.get_contract_relation_caps(partner_contract)
        is_form_valid, forms_exceptions = self.search_form_is_valid(data, False)
        has_postal_code, geos_exceptions = self.has_postal_code(postal_code, False)
        vendability = all([is_form_valid,
                           not is_suppressed,
                           not bc_is_capped,
                           not cr_is_capped,
                           has_postal_code])
        exceptions = forms_exceptions + suppression_exceptions + bc_caps_exceptions + cr_caps_exceptions + geos_exceptions
        return vendability, exceptions

    def get_contract_relation_caps(self, partner_contract):
        try:
            is_capped, exceptions = self.partner_contract_relation.get(
                partner_contract=partner_contract).is_capped()
            return is_capped, exceptions
        except models.ObjectDoesNotExist:
            return False, []

    def save(self, *args, **kwargs):
        # if self.pk:
        #         #     self.check_inherited_form_rules()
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

