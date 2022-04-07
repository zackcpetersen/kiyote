from django.db import models
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from accounts.mixins import UserChangeLogMixin
from buyers.response_parsers import BUYER_RESPONSE_PARSERS
from buyers.preprocessors import BUYER_PREPROCESSORS
from deliveries import DELIVERY_METHODS
from integrations.response_parsers import INTEGRATION_RESPONSE_PARSERS
from neutron.mixins import DeletionProtectionMixin, TimestampMixin


@receiver(pre_save, sender='deliveries.IntegrationDelivery')
def auto_add_integration_delivery_target(sender, instance, **kwargs):
    if not instance.base_delivery.target and hasattr(instance, 'integration_contract'):
        instance.base_delivery.target = instance.integration_contract.apiintegration.submit_url


def set_revenue_method(contract, delivery):
    # archived delivery cannot be revenue method
    if delivery.archived and contract.revenue_method == delivery:
        contract.revenue_method = None
        contract.save()
    if not contract.get_ancestors(include_self=True).filter(
            revenue_method__isnull=False).exists() and not delivery.archived:
        contract.revenue_method = delivery
        contract.save()


@receiver(post_save, sender='deliveries.IntegrationDelivery')
def auto_add_integration_delivery_contract_revenue_method(sender, instance, **kwargs):
    set_revenue_method(instance.integration_contract, instance)


@receiver(post_save, sender='deliveries.BuyerDelivery')
def auto_add_buyer_delivery_contract_revenue_method(sender, instance, **kwargs):
    set_revenue_method(instance.buyer_contract, instance)


pre_save.connect(auto_add_integration_delivery_target,
                 sender='deliveries.IntegrationDelivery')
post_save.connect(auto_add_integration_delivery_contract_revenue_method,
                  sender='deliveries.IntegrationDelivery')
post_save.connect(auto_add_buyer_delivery_contract_revenue_method,
                  sender='deliveries.BuyerDelivery')


class BaseDelivery(TimestampMixin, DeletionProtectionMixin, UserChangeLogMixin, models.Model):
    target = models.CharField(max_length=255)
    test_target = models.CharField(max_length=255, blank=True, null=True)
    type = models.CharField(max_length=255, choices=DELIVERY_METHODS)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['target', 'type'],
                                    name='unique_target_type_constraint')
        ]
        verbose_name_plural = 'Base Deliveries'


class BaseAbstractDelivery(UserChangeLogMixin, models.Model):
    base_delivery = models.ForeignKey('deliveries.BaseDelivery', on_delete=models.PROTECT)
    headers = models.JSONField(blank=True, null=True, help_text='For request headers on HttpPost or Subject for Email')
    archived = models.BooleanField(default=False)

    class Meta:
        abstract = True


class BuyerDelivery(BaseAbstractDelivery):
    buyer_contract = models.ForeignKey('buyers.BuyerContract',
                                       on_delete=models.PROTECT,
                                       related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=BUYER_RESPONSE_PARSERS)
    preprocessor = models.CharField(max_length=255, blank=True, null=True,
                                    choices=BUYER_PREPROCESSORS)

    class Meta:
        verbose_name_plural = 'Buyer Deliveries'


class IntegrationDelivery(BaseAbstractDelivery):
    integration_contract = models.ForeignKey('integrations.ApiIntegrationContract',
                                             on_delete=models.PROTECT,
                                             related_name='deliveries')
    response_parser = models.CharField(max_length=255, choices=INTEGRATION_RESPONSE_PARSERS)

    class Meta:
        verbose_name_plural = 'Integration Deliveries'
