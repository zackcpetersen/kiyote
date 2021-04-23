from django.db import models
from mptt.models import MPTTModel, TreeForeignKey

from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.mixins import ContractRelationCapsMixin, ScheduledStartMixin, StatusMixin
from locations.models import Location
from neutron.mixins import TimestampMixin


class Contract(TimestampMixin, StatusMixin, ScheduledStartMixin, MPTTModel):
    client = models.ForeignKey('clients.Client', on_delete=models.PROTECT)
    name = models.CharField(max_length=100, db_index=True)

    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')

    class Meta:
        abstract = True


class ContractRelation(ContractRelationCapsMixin):
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       related_name='contract_relations',
                                       on_delete=models.PROTECT)
    partner_contract = models.ForeignKey('partners.PartnerContract',
                                         related_name='contract_relations',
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
