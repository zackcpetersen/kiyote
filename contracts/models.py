from django.db import models, signals
from mptt.models import MPTTModel, TreeForeignKey

from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.mixins import ContractRelationCapsMixin, ScheduledStartMixin, StatusMixin
from forms.models import Field, Form
from neutron.mixins import TimestampMixin, DeletionProtectionMixin


class Vertical(DeletionProtectionMixin, models.Model):
    name = models.CharField(max_length=255, unique=True,
                            choices=contract_constants.VERTICAL_CHOICES)
    form = models.OneToOneField(Form,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True)

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=150)

    def __str__(self):
        return self.name


class Contract(TimestampMixin, DeletionProtectionMixin, StatusMixin, ScheduledStartMixin, MPTTModel):
    client = models.ForeignKey('clients.Client', on_delete=models.PROTECT,
                               related_name='%(class)ss')
    name = models.CharField(max_length=100, db_index=True)

    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')
    vertical = models.ForeignKey(Vertical, on_delete=models.SET_NULL,
                                 blank=True, null=True)
    tags = models.ManyToManyField('contracts.Tag', blank=True)

    def __str__(self):
        return '{} ({})'.format(self.name, self.pk)

    class Meta:
        abstract = True

    def get_contract_type(self):
        class_name = self.__class__.__name__
        if class_name == 'OfferContract':
            # isinstance(self, OfferContract) would require circular import
            contract = self.parent
        elif class_name in ['BuyerContract', 'PartnerContract', 'ApiIntegrationContract']:
            contract = self
        else:
            raise contract_exceptions.OfferBuyerPartnerContractRequiredException(self)
        return contract, class_name

    @property
    def inherited_status(self):
        """
        Returns highest level inherited status if not active and if it differs from self.status
        """
        contract, class_name = self.get_contract_type()
        inherited = contract.get_ancestors(include_self=True).exclude(
            status=self.status).exclude(status=contract_constants.STATUS_ACTIVE)
        if inherited:
            return inherited.first().status
        return self.status

    @property
    def active(self):
        return self.inherited_status == contract_constants.STATUS_ACTIVE

    @property
    def paused(self):
        return self.inherited_status == contract_constants.STATUS_PAUSED

    @property
    def inherited_fields(self):
        """
        Returns all inherited fields (including fields on self.form) - if contract is an OfferContract,
        this automatically grabs its parent and ancestor fields
        """
        contract, class_name = self.get_contract_type()
        ancestors = contract.get_ancestors(include_self=True).prefetch_related('form__fields')
        form_fields = Field.objects.none()
        for ancestor in ancestors:
            if ancestor.form:
                form_fields |= ancestor.form.fields.all().select_related(
                    'form__offercontract', 'form__buyercontract')
        if 'Buyer' in class_name:
            form_fields = form_fields.order_by('form__buyercontract__level', 'order')
        elif 'Partner' in class_name:
            form_fields = form_fields.order_by('form__partnercontract__level', 'order')
        elif 'Offer' in class_name and self.form:
            form_fields |= self.form.fields.all().order_by(
                'order').select_related('form__offercontract', 'form__buyercontract')
        return form_fields

    @property
    def inherited_tags(self):
        contract, class_name = self.get_contract_type()
        ancestors = contract.get_ancestors(include_self=True)
        contract_tags = list(ancestors.values_list('tags__pk', flat=True))
        if 'Offer' in class_name and self.tags.exists():
            contract_tags.extend(list(self.tags.values_list('pk', flat=True)))
        return Tag.objects.filter(pk__in=contract_tags).distinct()


class ContractRelation(ContractRelationCapsMixin):
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       null=True,
                                       blank=True,
                                       related_name='contract_relations',
                                       on_delete=models.PROTECT)
    partner_contract = models.ForeignKey('partners.PartnerContract',
                                         related_name='contract_relations',
                                         on_delete=models.PROTECT)
    integration_contract = models.ForeignKey('integrations.ApiIntegrationContract',
                                             null=True,
                                             blank=True,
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
                                    name='unique_buyer_contract_relation'),
            models.UniqueConstraint(fields=['integration_contract', 'partner_contract'],
                                    name='unique_integration_contract_relation')
        ]

    def __str__(self):
        return 'Contract Relation: Buyer: {}\nPartner: {}\nIntegration: {}'.format(
            self.buyer_contract, self.partner_contract, self.integration_contract)
