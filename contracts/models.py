from django.core.validators import RegexValidator
from django.db import models
from mptt.models import MPTTModel, TreeForeignKey

from accounts.mixins import UserChangeLogMixin
from caps.mixins import ContractCapsMixin
from contracts import constants as contract_constants
from contracts import exceptions as contract_exceptions
from contracts.mixins import ContractNotesMixin, InheritedFieldsMixin, InheritedInjectedFieldsMixin, \
    ScheduledStartMixin, StatusMixin
from forms.models import AdditionalFormContent, Form
from neutron.mixins import TimestampMixin, DeletionProtectionMixin


class Vertical(DeletionProtectionMixin, UserChangeLogMixin, models.Model):
    name = models.CharField(max_length=255, unique=True,
                            choices=contract_constants.VERTICAL_CHOICES)
    form = models.OneToOneField(Form,
                                on_delete=models.SET_NULL,
                                null=True,
                                blank=True)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.form is None:
            self.form = Form.objects.create()
        super(Vertical, self).save(*args, **kwargs)


class Tag(UserChangeLogMixin, models.Model):
    name = models.CharField(max_length=150, unique=True, validators=[RegexValidator(
        regex=r"^[a-z0-9-_]+$",
        message='Tag name must be lowercase and not contain any special characters or numbers.')])

    def __str__(self):
        return self.name


class Contract(TimestampMixin, DeletionProtectionMixin, UserChangeLogMixin, StatusMixin, ScheduledStartMixin, ContractCapsMixin,
               InheritedFieldsMixin, InheritedInjectedFieldsMixin, ContractNotesMixin, MPTTModel):
    client = models.ForeignKey('clients.Client', on_delete=models.PROTECT,
                               related_name='%(class)ss')
    name = models.CharField(max_length=100, db_index=True)

    parent = TreeForeignKey('self', on_delete=models.CASCADE, null=True,
                            blank=True, related_name='children')
    tags = models.ManyToManyField('contracts.Tag', blank=True)
    watched_by = models.ManyToManyField('accounts.User', blank=True, related_name='%(class)ss')

    def __str__(self):
        return f'Contract: {self.name}, {self.pk} - Client: {self.client.name}'

    class Meta:
        abstract = True

    @staticmethod
    def vendability_check(vendable_method_checks, exit_on_exception=True):
        exceptions = []
        # Run through checks here
        for vendable in vendable_method_checks:
            arguments = vendable.get('args', [])
            if arguments:
                response, exception = vendable['method'](*arguments)
            else:
                response, exception = vendable['method']()

            if exception and exit_on_exception:
                # Return the most recent exception
                return False, exception
            else:
                exceptions.extend(exception)

        # This checks if exit_on_exception is set to False, we return vendability
        # with all the exceptions
        if not exit_on_exception and exceptions:
            return False, exceptions
        elif not exit_on_exception:
            return True, exceptions

        # If the function makes it here, the Contract was vendable
        return True, exceptions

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
    def active(self):
        return self.inherited_status == contract_constants.STATUS_ACTIVE

    @property
    def paused(self):
        return self.inherited_status == contract_constants.STATUS_PAUSED

    # Adding this attr to mixins causes circular import
    @property
    def inherited_additional_form_content(self):
        contract, class_name = self.get_contract_type()
        ancestors = contract.get_ancestors(include_self=True)
        inherited_additional_content_pks = ancestors.filter(
            form__additional_form_content__isnull=False).values_list(
            'form__additional_form_content__pk', flat=True)
        if 'Offer' in class_name and self.form.additional_form_content.exists():
            inherited_additional_content_pks |= self.form.additional_form_content.values_list(
                'pk', flat=True)
        return AdditionalFormContent.objects.filter(pk__in=inherited_additional_content_pks)

    @property
    def inherited_tags(self):
        contract, class_name = self.get_contract_type()
        ancestors = contract.get_ancestors(include_self=True)
        contract_tags = list(ancestors.values_list('tags__pk', flat=True))
        if 'Offer' in class_name and self.tags.exists():
            contract_tags.extend(list(self.tags.values_list('pk', flat=True)))
        return Tag.objects.filter(pk__in=contract_tags).distinct()


class ContractRelation(UserChangeLogMixin, ContractCapsMixin):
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
