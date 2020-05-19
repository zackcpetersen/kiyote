from django.db import models
from mptt.models import MPTTModel, TreeForeignKey

from contracts.mixins import ContractRelationCapsMixin


class Contract(MPTTModel):
    client = models.ForeignKey('clients.Client', on_delete=models.PROTECT)
    name = models.CharField(max_length=100, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')

    class Meta:
        abstract = True


class ContractRelation(ContractRelationCapsMixin):
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       related_name='partner_contract_relation',
                                       on_delete=models.PROTECT)
    partner_contract = models.ForeignKey('partners.PartnerContract',
                                         related_name='buyer_contract_relation',
                                         on_delete=models.PROTECT)
    suppressed = models.BooleanField(default=False)
    pricing_tier_group = models.ForeignKey('partners.PricingTierGroup',
                                           null=True,
                                           blank=True,
                                           on_delete=models.SET_NULL)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['buyer_contract', 'partner_contract'],
                                    name='unique_contract_relation')
        ]

    def __str__(self):
        return 'Contract Relation: {} and {}'.format(self.buyer_contract,
                                                     self.partner_contract)
